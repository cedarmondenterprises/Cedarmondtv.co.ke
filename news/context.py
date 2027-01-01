from django.conf import settings

from .models import AdPlacement, AdSenseConfiguration, Article, BreakingNewsTicker, Category, LiveBlog, Page
from django.utils import timezone
from datetime import timedelta


def site(request):
    pages = list(Page.objects.filter(published=True).defer('body'))
    pages_by_slug = {page.slug: page for page in pages}
    from django.db.models import Q
    ads = {item.position: item for item in AdPlacement.objects.filter(active=True).filter(Q(ends_at__isnull=True)|Q(ends_at__gt=timezone.now()))}
    current_time = timezone.now()
    breaking_ticker = BreakingNewsTicker.objects.filter(active=True, starts_at__lte=current_time, ends_at__gt=current_time).first()
    adsense_config = AdSenseConfiguration.objects.first()
    return {
        'has_live_coverage': LiveBlog.objects.filter(status__in=['live','closed']).exists(),
        'categories': Category.objects.filter(article__status='published', article__published_at__lte=current_time).distinct(),
        'breaking_story': None,  # Bar only for manually set urgent ticker
        'breaking_ticker': breaking_ticker,
        'site_url': settings.SITE_URL,
        'canonical': settings.SITE_URL + request.path,
        'seo_title': 'Cedarmond TV | Kenya, in perspective.',
        'seo_description': 'Kenyan news and analysis covering politics, business, counties, culture and sport.',
        'seo_image': settings.SITE_URL + settings.STATIC_URL + 'cedarmond-mark.svg',
        'seo_image_alt': 'Cedarmond TV',
        'noindex': False,
        'header_ad': ads.get('header'),
        'sidebar_ad': ads.get('sidebar'),
        'adsense_config': adsense_config,
        'newsletter_enabled': settings.NEWSLETTER_ENABLED,
        'social_links': [(label,url) for label,url in [('WhatsApp Channel',settings.WHATSAPP_CHANNEL_URL),('X',settings.X_URL),('Facebook',settings.FACEBOOK_URL),('Instagram',settings.INSTAGRAM_URL),('YouTube',settings.YOUTUBE_URL)] if url],
        'footer_pages': pages,
        'privacy_page': next((page for page in pages if page.slug == 'privacy'), None),
        'about_page': next((page for page in pages if page.slug == 'about'), None),
        'editorial_page': pages_by_slug.get('editorial-standards'),
        'corrections_page': pages_by_slug.get('corrections'),
        'advertising_page': pages_by_slug.get('advertising'),
        'cookies_page': pages_by_slug.get('cookies'),
        'terms_page': pages_by_slug.get('terms'),
    }


def admin_dashboard(request):
    if request.path_info.rstrip('/') != '/admin' or not getattr(getattr(request, 'user', None), 'is_staff', False):
        return {}
    from datetime import timedelta
    from django.db.models import Sum
    from .models import ArticleDailyView, StoryComment

    today = timezone.localdate()
    week_start = today - timedelta(days=6)
    weekly_views = ArticleDailyView.objects.filter(viewed_on__gte=week_start, viewed_on__lte=today)
    return {
        'dashboard_drafts': Article.objects.filter(status='draft').count(),
        'dashboard_review': Article.objects.filter(status='review').count(),
        'dashboard_published': Article.objects.filter(status='published', published_at__lte=timezone.now()).count(),
        'dashboard_pending_comments': StoryComment.objects.filter(status=StoryComment.PENDING).count(),
        'dashboard_weekly_views': weekly_views.aggregate(total=Sum('view_count'))['total'] or 0,
        'dashboard_recent_articles': Article.objects.select_related('category').order_by('-updated_at')[:6],
    }
