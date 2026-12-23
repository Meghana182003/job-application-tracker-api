import csv

from django.db.models import Count
from django.http import HttpResponse
from rest_framework import generics, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import JobApplication
from .serializers import JobApplicationSerializer, RegisterSerializer


class RegisterView(generics.CreateAPIView):
    """Create a new user account (no login needed)."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class JobApplicationViewSet(viewsets.ModelViewSet):
    """CRUD for the logged-in user's job applications.

    Supports filtering (?status=interview&company=Infosys), search (?search=python),
    ordering (?ordering=applied_date) and pagination (?page=2).
    """

    serializer_class = JobApplicationSerializer
    filterset_fields = ["status", "company", "applied_date"]
    search_fields = ["company", "role", "notes"]
    ordering_fields = ["applied_date", "company", "status"]

    def get_queryset(self):
        # Users only ever see their own applications.
        return JobApplication.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        """Count of applications per status."""
        rows = (
            self.get_queryset()
            .values("status")
            .annotate(total=Count("id"))
            .order_by("status")
        )
        return Response({row["status"]: row["total"] for row in rows})

    @action(detail=False, methods=["get"], url_path="export")
    def export_csv(self, request):
        """Download all of the user's applications as a CSV file."""
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="applications.csv"'
        writer = csv.writer(response)
        writer.writerow(["company", "role", "status", "applied_date", "job_link", "notes"])
        for app in self.filter_queryset(self.get_queryset()):
            writer.writerow(
                [app.company, app.role, app.status, app.applied_date, app.job_link, app.notes]
            )
        return response
