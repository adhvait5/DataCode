from hashlib import sha256

from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from apps.datasets.validation import PUBLIC, parse, read

from .models import Category
from .selectors import published
from .serializers import CategorySerializer, Column, DatasetInfo, Detail, Summary


@api_view(["GET"])
def problems(request):
    query = published()
    for key, lookup in [
        ("difficulty", "problem__difficulty__iexact"),
        ("category", "problem__categories__slug"),
        ("search", "problem__title__icontains"),
    ]:
        if value := request.query_params.get(key):
            query = query.filter(**{lookup: value})
    pager = PageNumberPagination()
    pager.page_size = 20
    return pager.get_paginated_response(
        Summary(pager.paginate_queryset(query, request), many=True).data
    )


@api_view(["GET"])
def categories(request):
    query = (
        Category.objects.filter(problem__problemversion__in=published())
        .distinct()
        .order_by("slug")
    )
    return Response(CategorySerializer(query, many=True).data)


@api_view(["GET"])
def detail(request, slug):
    return Response(Detail(get_object_or_404(published(), problem__slug=slug)).data)


@api_view(["GET"])
def dataset(request, slug, section="info", name=None):
    data = get_object_or_404(published(), problem__slug=slug).dataset_version
    if section == "info":
        return Response(DatasetInfo(data).data)
    if section == "dictionary":
        return Response(Column(data.datasetcolumn_set.all(), many=True).data)
    filename = name or request.query_params.get("file", "train.csv")
    if filename not in PUBLIC:
        raise Http404
    try:
        content = read(getattr(data, PUBLIC[filename]))
        if sha256(content).hexdigest() != data.checksums.get(filename):
            raise Http404
        if section == "preview":
            header, rows = parse(content)
            return Response({"columns": header, "rows": rows[:10]})
    except ValidationError as exc:
        raise Http404 from exc
    response = HttpResponse(content, content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
