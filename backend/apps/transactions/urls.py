from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.transactions.views import CustomerViewSet, TransactionImportViewSet, TransactionViewSet

router = DefaultRouter()
router.register("records", TransactionViewSet, basename="transactions")
router.register("imports", TransactionImportViewSet, basename="transaction-imports")
router.register("customers", CustomerViewSet, basename="customers")

urlpatterns = [path("", include(router.urls))]

# Routes: /records/, /imports/, /customers/
