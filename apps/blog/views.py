from django.core.cache import cache
from django.db.models import Count
from django.http import Http404
from django.utils.text import slugify
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.blog.constants import (
    CACHE_TIMEOUT_SECONDS,
    CATEGORY_CACHE_KEY,
    POSTS_PAGE_SIZE,
    TAG_CACHE_KEY,
)
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.permissions import IsPostAuthor, IsPostAuthorOrStaff
from apps.blog.serializers import (
    CategorySerializer,
    CommentCreateSerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email


def get_object_or_404_by_pk(queryset, pk):
    """Get an object by primary key and turn malformed IDs into HTTP 404."""
    try:
        return queryset.get(pk=pk)
    except (queryset.model.DoesNotExist, ValueError, TypeError):
        raise Http404


def generate_unique_post_slug(title: str) -> str:
    """Generate a unique slug using the same suffix pattern as the seed."""
    base_slug = slugify(title) or "post"
    max_length = Post._meta.get_field("slug").max_length
    base_slug = base_slug[:max_length].rstrip("-") or "post"
    slug = base_slug
    suffix = 2

    while Post.objects.filter(slug=slug).exists():
        ending = f"-{suffix}"
        slug = f"{base_slug[: max_length - len(ending)]}{ending}"
        suffix += 1

    return slug


class CategoryViewSet(viewsets.ViewSet):
    """Provide a cached list of available categories."""
    
    permission_classes = [AllowAny]

    def list(self, request):
        cached_data = cache.get(CATEGORY_CACHE_KEY)
        if cached_data is not None:
            return Response(cached_data)

        queryset = Category.objects.order_by("name")
        data = CategorySerializer(queryset, many=True).data
        cache.set(CATEGORY_CACHE_KEY, data, timeout=CACHE_TIMEOUT_SECONDS)
        return Response(data)


class TagViewSet(viewsets.ViewSet):
    """Provide a cached list of available tags."""
    
    permission_classes = [AllowAny]

    def list(self, request):
        cached_data = cache.get(TAG_CACHE_KEY)
        if cached_data is not None:
            return Response(cached_data)

        queryset = Tag.objects.order_by("name")
        data = TagSerializer(queryset, many=True).data
        cache.set(TAG_CACHE_KEY, data, timeout=CACHE_TIMEOUT_SECONDS)
        return Response(data)


class PostsPagination(PageNumberPagination):
    """Configure pagination for post list responses."""
    
    page_size = POSTS_PAGE_SIZE


class PostViewSet(viewsets.ViewSet):
    """Handle post operations and nested comment endpoints."""
    
    pagination_class = PostsPagination

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        if self.action == "comments" and self.request.method == "GET":
            return [AllowAny()]
        if self.action == "partial_update":
            return [IsAuthenticated(), IsPostAuthor()]
        if self.action == "destroy":
            return [IsAuthenticated(), IsPostAuthorOrStaff()]
        return [IsAuthenticated()]

    def get_post_queryset(self):
        return (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .annotate(comments_count=Count("comment", distinct=True))
        )

    def list(self, request):
        queryset = (
            self.get_post_queryset()
            .filter(status=Post.Status.PUBLISHED)
            .order_by("-created_at", "-id")
        )

        category_slug = request.query_params.get("category")
        if category_slug is not None:
            queryset = queryset.filter(category__slug=category_slug)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = PostListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def retrieve(self, request, pk=None):
        post = get_object_or_404_by_pk(self.get_post_queryset(), pk)

        if post.status != Post.Status.PUBLISHED:
            if (
                not request.user.is_authenticated
                or post.author_id != request.user.id
            ):
                raise Http404

        return Response(PostDetailSerializer(post).data)

    def create(self, request):
        serializer = PostWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.save(
            author=request.user,
            slug=generate_unique_post_slug(
                serializer.validated_data["title"]
            ),
        )
        post = self.get_post_queryset().get(pk=post.pk)

        return Response(
            PostDetailSerializer(post).data,
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, pk=None):
        post = get_object_or_404_by_pk(Post.objects.all(), pk)
        self.check_object_permissions(request, post)

        serializer = PostWriteSerializer(
            post,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        post = self.get_post_queryset().get(pk=post.pk)
        return Response(PostDetailSerializer(post).data)

    def destroy(self, request, pk=None):
        post = get_object_or_404_by_pk(Post.objects.all(), pk)
        self.check_object_permissions(request, post)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="comments")
    def comments(self, request, pk=None):
        post = get_object_or_404_by_pk(
            Post.objects.select_related("author"),
            pk,
        )

        if post.status != Post.Status.PUBLISHED:
            raise Http404

        if request.method == "GET":
            comments = (
                Comment.objects.filter(post=post)
                .select_related("author")
                .order_by("created_at", "id")
            )
            return Response(CommentSerializer(comments, many=True).data)

        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = Comment.objects.create(
            post=post,
            author=request.user,
            body=serializer.validated_data["body"],
        )
        send_new_comment_email.delay(comment.id)

        return Response(
            CommentSerializer(comment).data,
            status=status.HTTP_201_CREATED,
        )
