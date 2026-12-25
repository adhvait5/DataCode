from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import JSONParser
from rest_framework.response import Response

from apps.problems.selectors import published

from . import selectors, serializers, services


@api_view(["GET"])
def csrf(request):
    return Response({"csrfToken": get_token(request)})


@api_view(["POST"])
@parser_classes([JSONParser])
@csrf_protect
def create(request):
    form = serializers.Request(data=request.data)
    form.is_valid(raise_exception=True)
    data = form.validated_data
    revision = get_object_or_404(published(), pk=data["problem_version"])
    pk = services.enqueue(
        selectors.practice_user(), revision, data["mode"], data["source_code"]
    )
    job = selectors.submission(pk)
    return Response(
        serializers.Detail(job).data,
        status=503 if job.status == "SYSTEM_ERROR" else 202,
    )


@api_view(["GET"])
def detail(request, pk):
    return Response(serializers.Detail(selectors.submission(pk)).data)


@api_view(["GET"])
def progress(request):
    return Response(serializers.Progress(selectors.progress(), many=True).data)
