from django.shortcuts import render

from accounts.decorators import role_required
from core.utils import log_activity

from .exports import export_excel, export_pdf
from .forms import ReportFilterForm
from .services import build_report


@role_required("Manager")
def report_page(request):
    """6.2 select report type -> 6.3 filters -> 6.4 valid? -> 6.5 fetch -> 6.6 found? -> 6.7/6.8 totals + display."""
    form = ReportFilterForm(request.GET or None)
    report = None
    if form.is_bound and form.is_valid():
        report = build_report(form.cleaned_data)
        export = request.GET.get("export")
        if export in ("xlsx", "pdf"):  # 6.9 export report
            log_activity(request.user, f"Exported {report['title']} as {export.upper()}")
            return export_excel(report) if export == "xlsx" else export_pdf(report)
    query = request.GET.copy()
    query.pop("export", None)
    return render(request, "reports/report.html", {"form": form, "report": report, "qs": query.urlencode()})
