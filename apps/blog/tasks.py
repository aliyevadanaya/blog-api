from celery import shared_task
from django.core.mail import send_mail

from apps.blog.models import Comment


@shared_task
def send_new_comment_email(comment_id: int) -> None:
    """Send an email notification to the post author about a new comment."""
    
    comment = (
        Comment.objects.select_related("author", "post__author")
        .get(pk=comment_id)
    )

    post_author = comment.post.author
    if comment.author_id == post_author.id:
        return

    comment_author_name = (
        f"{comment.author.first_name} {comment.author.last_name}"
    ).strip()
    message = (
        f"{comment_author_name} left a new comment on your post.\n\n"
        f"{comment.body}"
    )

    send_mail(
        subject=f'New comment on "{comment.post.title}"',
        message=message,
        from_email=None,
        recipient_list=[post_author.email],
        fail_silently=False,
    )
