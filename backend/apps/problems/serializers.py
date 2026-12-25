from rest_framework import serializers as s

from apps.datasets.models import DatasetColumn, DatasetVersion
from apps.evaluations.models import EvaluationConfig

from .models import Category, ProblemVersion


class CategorySerializer(s.ModelSerializer):
    class Meta:
        model = Category
        fields = ("name", "slug")


class Summary(s.ModelSerializer):
    title = s.CharField(source="problem.title")
    slug = s.CharField(source="problem.slug")
    difficulty = s.CharField(source="problem.difficulty")
    categories = CategorySerializer(many=True, source="problem.categories")
    metric = s.CharField(source="evaluationconfig.metric")

    class Meta:
        model = ProblemVersion
        fields = (
            "id",
            "version",
            "title",
            "slug",
            "difficulty",
            "categories",
            "task_type",
            "metric",
        )


class Evaluation(s.ModelSerializer):
    class Meta:
        model = EvaluationConfig
        fields = ("metric", "direction", "prediction_type", "acceptance_threshold")


class Detail(Summary):
    evaluation = Evaluation(source="evaluationconfig")

    class Meta(Summary.Meta):
        fields = Summary.Meta.fields + (
            "evaluation",
            "business_context",
            "description",
            "starter_code",
            "time_limit_seconds",
            "memory_limit_mb",
            "cpu_limit",
        )


class DatasetInfo(s.ModelSerializer):
    class Meta:
        model = DatasetVersion
        fields = (
            "version",
            "id_column",
            "target_column",
            "prediction_column",
            "train_row_count",
            "test_row_count",
        )


class Column(s.ModelSerializer):
    class Meta:
        model = DatasetColumn
        fields = (
            "name",
            "description",
            "data_type",
            "nullable",
            "role",
            "display_order",
        )
