from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class PaginacionEquipos(PageNumberPagination):
    page_size = 20
    page_query_param = "pagina"

    def get_paginated_response(self, data):
        return Response({"total": self.page.paginator.count,
                         "pagina": self.page.number, "items": data})
