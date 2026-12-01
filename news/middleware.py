from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpResponsePermanentRedirect
from django.http.request import split_domain_port


class CanonicalHostMiddleware:
    """Redirect the public www alias to the configured site origin."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.canonical_url = settings.SITE_URL
        self.www_host = f'www.{urlsplit(self.canonical_url).hostname}'

    def __call__(self, request):
        host, _ = split_domain_port(request.get_host())
        if host == self.www_host:
            return HttpResponsePermanentRedirect(
                self.canonical_url + request.get_full_path(),
                preserve_request=request.method not in ('GET', 'HEAD'),
            )
        return self.get_response(request)
