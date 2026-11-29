from rest_framework.permissions import BasePermission


class IsPostAuthor(BasePermission):
    message = "Only the post author may change this post."

    def has_object_permission(self, request, view, obj) -> bool:
        return obj.author_id == request.user.id


class IsPostAuthorOrStaff(BasePermission):
    message = "Only the post author or a staff user may delete this post."

    def has_object_permission(self, request, view, obj) -> bool:
        return obj.author_id == request.user.id or request.user.is_staff
