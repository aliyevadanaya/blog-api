from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.blog.models import Category, Comment, Post, Tag

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    """Serialize category information."""
    
    class Meta:
        model = Category
        fields = ("id", "name", "slug")


class TagSerializer(serializers.ModelSerializer):
    """Serialize tag information."""
    
    class Meta:
        model = Tag
        fields = ("id", "name", "slug")


class PostAuthorSerializer(serializers.ModelSerializer):
    """Serialize author information included in post responses."""
    
    class Meta:
        model = User
        fields = ("id", "first_name", "last_name")


class PostListSerializer(serializers.ModelSerializer):
    """Serialize post data for paginated list responses."""
    
    author = PostAuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = (
            "id", "title", "slug", "author", "category", "tags",
            "comments_count", "created_at",
        )


class PostDetailSerializer(PostListSerializer):
    """Extend post list data with full post content."""
    
    class Meta(PostListSerializer.Meta):
        fields = PostListSerializer.Meta.fields + ("body", "updated_at")


class PostWriteSerializer(serializers.ModelSerializer):
    """Validate data used to create and update posts."""
    
    class Meta:
        model = Post
        fields = ("title", "body", "category", "tags", "status")

    def validate_title(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value

    def validate_body(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value


class CommentAuthorSerializer(serializers.ModelSerializer):
    """Serialize author information included in comment responses."""
    
    class Meta:
        model = User
        fields = ("id", "first_name", "last_name")


class CommentSerializer(serializers.ModelSerializer):
    """Serialize comment data with author information."""
    
    author = CommentAuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "author", "body", "created_at")


class CommentCreateSerializer(serializers.Serializer):
    """Validate data submitted when creating a comment."""
    
    body = serializers.CharField()

    def validate_body(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value
