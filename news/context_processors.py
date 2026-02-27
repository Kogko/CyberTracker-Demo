from .models import Review

def pending_reviews_count(request):
    if request.user.is_authenticated:
        pending_count = Review.objects.filter(status=Review.STATUS_PENDING).count()
        return {'global_pending_count': pending_count}
    return {}
