from rest_framework.authentication import SessionAuthentication


class CsrfExemptSessionAuthentication(SessionAuthentication):
    """
    Session authentication without CSRF enforcement.
    Used for the REST API since the React frontend runs on a
    different port during development (5173 vs 8000).
    """

    def enforce_csrf(self, request):
        return  # skip CSRF check for API endpoints
