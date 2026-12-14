import asyncio
import re
import flet as ft

try:
    from flet_webview_all import FletWebviewAll
except Exception:
    FletWebviewAll = None

try:
    import flet_permission_handler as fph
except Exception:
    fph = None

try:
    from core.lab_guides import explain_result, parse_qr_lab_payload
except Exception as _lab_import_error:  # الملف core/lab_guides.py غير موجود أو pypdf غير مثبتة
    explain_result = None
    parse_qr_lab_payload = None
    LAB_IMPORT_ERROR = str(_lab_import_error)
else:
    LAB_IMPORT_ERROR = ""


SCANNER_URL = "https://algeria4store-sketch.github.io/qr-scanner-page/scanner.html"

# ألوان حالات النتائج
KIND_COLORS = {
    "high": "#B91C1C",
    "low": "#C2410C",
    "normal": "#15803D",
    "attention": "#B91C1C",
    "neutral": "#475569",
}
KIND_BG = {
    "high": "#FEE2E2",
    "low": "#FFEDD5",
    "normal": "#DCFCE7",
    "attention": "#FEE2E2",
    "neutral": "#F1F5F9",
}


def is_valid_url(text: str) -> bool:
    pattern = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)
    return bool(pattern.match(text.strip()))


# ---------------------------------------------------------------------------
# بناء واجهة الشرح المبسّط (دوال مستقلة عن الصفحة لتسهيل الاختبار)
# ---------------------------------------------------------------------------
def _chip(text: str, kind: str) -> ft.Control:
    return ft.Container(
        content=ft.Text(
            text,
            size=12,
            weight=ft.FontWeight.BOLD,
            color=KIND_COLORS.get(kind, "#475569"),
        ),
        bgcolor=KIND_BG.get(kind, "#F1F5F9"),
        padding=ft.Padding(left=10, right=10, top=4, bottom=4),
        border_radius=12,
    )


def _heading(text: str) -> ft.Control:
    return ft.Text(text, size=17, weight=ft.FontWeight.BOLD, color="#0F172A")


def _card(controls: list) -> ft.Control:
    return ft.Container(
        bgcolor="#FFFFFF",
        border_radius=12,
        padding=16,
        border=ft.Border.all(1.5, "#E2E8F0"),
        content=ft.Column(spacing=8, controls=controls),
    )


def _bar_row(bar: dict) -> ft.Control:
    fill = max(1, min(int(round(bar.get("bar_pct") or 0)), 200))
    rest = max(1, 200 - fill)
    color = KIND_COLORS.get(bar.get("kind"), "#475569")
    track = ft.Container(
        height=10,
        border_radius=5,
        bgcolor="#E2E8F0",
        content=ft.Row(
            spacing=0,
            controls=[
                ft.Container(expand=fill, bgcolor=color, border_radius=5),
                ft.Container(expand=rest),
            ],
        ),
    )
    side = "من الحد الأدنى" if bar.get("ref_side") == "lower" else "من الحد الأعلى"
    return ft.Column(
        spacing=4,
        controls=[
            ft.Text(bar.get("label", ""), size=13, weight=ft.FontWeight.BOLD, color="#0F172A"),
            track,
            ft.Text(
                f"{bar.get('pct')}% {side} — {bar.get('norm_info', '')}",
                size=12,
                color="#475569",
            ),
        ],
    )


def _element_card(c: dict) -> ft.Control:
    kind = c.get("status_kind", "neutral")
    controls = [
        ft.Text(c.get("display_name", ""), size=15, weight=ft.FontWeight.BOLD, color="#0F172A"),
        ft.Row(controls=[_chip(c.get("status_label", ""), kind)], wrap=True),
        ft.Text(
            f"القراءة: {c.get('reading', '')}   |   المرجع: {c.get('norm', '')}",
            size=13,
            color="#334155",
            selectable=True,
        ),
        ft.Text(c.get("role", ""), size=13, color="#64748B"),
        ft.Text(c.get("note", ""), size=13, color="#0F172A"),
    ]
    return _card(controls)


def build_explanation_controls(explanation: dict, on_back) -> list:
    """يحوّل ناتج build_lab_explanation إلى عناصر واجهة."""
    controls: list = [
        ft.Row(
            controls=[
                ft.Text("شرح مبسّط للتحليل", size=22, weight=ft.FontWeight.BOLD, color="#0F172A", expand=True),
                ft.OutlinedButton("رجوع", icon=ft.Icons.ARROW_BACK, on_click=on_back),
            ],
        ),
        ft.Text(explanation.get("title", ""), size=16, weight=ft.FontWeight.BOLD, color="#0F4C81"),
        _card([ft.Text(explanation.get("overview", ""), size=14, color="#0F172A")]),
    ]

    bars = explanation.get("chart_bars") or []
    if bars:
        controls.append(_heading("مقارنة بالحد المرجعي"))
        controls.append(
            _card(
                [ft.Text("100% = الحد الأعلى المرجعي. كلما اقترب الشريط من نهاية المقياس فالقيمة أبعد عن المعتاد.",
                         size=12, color="#64748B")]
                + [_bar_row(b) for b in bars]
            )
        )

    cards = explanation.get("element_cards") or []
    if cards:
        controls.append(_heading("تفاصيل العناصر بلغة بسيطة"))
        controls.extend(_element_card(c) for c in cards)

    patterns = explanation.get("patterns") or []
    if patterns:
        controls.append(_heading("ملاحظات تجمع أكثر من عنصر"))
        controls.append(_card([ft.Text("• " + p, size=13, color="#0F172A") for p in patterns]))

    questions = explanation.get("questions") or []
    if questions:
        controls.append(_heading("أسئلة مقترحة للطبيب"))
        controls.append(_card([ft.Text("• " + q, size=13, color="#0F172A") for q in questions]))

    controls.append(
        ft.Container(
            bgcolor="#FEF3C7",
            border_radius=10,
            padding=12,
            content=ft.Text(explanation.get("disclaimer", ""), size=12, color="#92400E"),
        )
    )
    return controls


def main(page: ft.Page):
    page.title = "ماسح كود QR"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F1F5F9"
    page.padding = 20

    scanner_url = SCANNER_URL
    current_link = ""

    platform_name = str(getattr(page.platform, "value", page.platform)).lower()
    is_mobile = "android" in platform_name or "ios" in platform_name
    use_inapp = is_mobile and FletWebviewAll is not None and fph is not None

    url_launcher = ft.UrlLauncher()
    permission_handler = fph.PermissionHandler() if fph is not None else None
    for service in (url_launcher, permission_handler):
        if service is None:
            continue
        try:
            page.services.append(service)
        except Exception:
            pass

    status_text = ft.Text(
        value="الحالة: جاهز للمسح",
        size=13,
        weight=ft.FontWeight.BOLD,
        color="#0F4C81",
    )

    link_text = ft.Text(
        value="لم يتم مسح أي رابط بعد.",
        size=15,
        color="#0F172A",
        selectable=True,
    )

    def show_toast(message: str, bg_color: str = "#0F4C81"):
        try:
            page.snack_bar = ft.SnackBar(
                content=ft.Text(message, color="#FFFFFF"),
                bgcolor=bg_color,
            )
            page.snack_bar.open = True
            page.update()
        except Exception:
            pass

    def set_scanned_link(raw_value: str):
        nonlocal current_link
        cleaned = (raw_value or "").strip()
        if not cleaned:
            return
        current_link = cleaned
        link_text.value = cleaned
        copy_button.disabled = False
        open_button.disabled = not is_valid_url(cleaned)
        analyze_button.disabled = False
        status_text.value = (
            "الحالة: تم التقاط رابط صالح"
            if is_valid_url(cleaned)
            else "الحالة: تم التقاط نص"
        )
        page.update()

    async def _open_url_async(target: str):
        """فتح رابط في متصفح الهاتف (الخارجي)."""
        try:
            ok = await url_launcher.launch_url(
                target, mode=ft.LaunchMode.EXTERNAL_APPLICATION
            )
        except Exception as exc:
            status_text.value = f"الحالة: تعذر الفتح ({exc})"
            page.update()
            return

        if ok is False:
            status_text.value = "الحالة: رفض النظام فتح الرابط"
            page.update()
            return

        if target == scanner_url:
            status_text.value = (
                "الحالة: تم فتح شاشة الكاميرا — وافق على إذن الكاميرا ثم وجّهها نحو الرمز"
            )
            page.update()

    # ---------- الماسح داخل التطبيق (بدون متصفح) ----------
    def close_scanner(e=None):
        scanner_holder.controls = []
        scanner_holder.visible = False
        main_view.visible = True
        page.update()

    def on_js_message(e):
        # تصل هنا النتيجة المرسلة من صفحة المسح عبر FletBridge
        set_scanned_link(getattr(e, "message_body", ""))
        close_scanner()

    async def _open_scanner_inapp():
        try:
            status = await permission_handler.request(fph.Permission.CAMERA)
        except Exception as exc:
            status_text.value = f"الحالة: تعذر طلب إذن الكاميرا ({exc})"
            page.update()
            return

        granted = bool(status) and status.name.lower() == "granted"
        if not granted:
            status_text.value = (
                "الحالة: لم يُمنح إذن الكاميرا — فعّله من إعدادات التطبيق ثم أعد المحاولة"
            )
            page.update()
            return

        webview = FletWebviewAll(
            url=scanner_url,
            expand=True,
            allow_webview_permissions=True,
            javascript_channels=["FletBridge"],
            on_javascript_message=on_js_message,
            ad_block_enabled=False,
        )
        close_button = ft.TextButton(
            "إغلاق الكاميرا",
            icon=ft.Icons.CLOSE,
            on_click=close_scanner,
        )
        scanner_holder.controls = [close_button, webview]
        scanner_holder.visible = True
        main_view.visible = False
        status_text.value = "الحالة: وجّه الكاميرا نحو الرمز"
        page.update()

    # ---------- تحليل نتيجة التحليل (QR → PDF → شرح مبسّط) ----------
    def close_analysis(e=None):
        analysis_holder.controls = []
        analysis_holder.visible = False
        main_view.visible = True
        page.update()

    async def _analyze_async(raw: str):
        if explain_result is None:
            status_text.value = f"الحالة: وحدة التحليل غير متاحة ({LAB_IMPORT_ERROR})"
            analyze_button.disabled = False
            page.update()
            return

        analyze_button.disabled = True
        status_text.value = "الحالة: جاري تحميل ملف النتيجة وقراءته..."
        page.update()
        try:
            item = parse_qr_lab_payload(raw)
            # عملية شبكة: تُنفَّذ في خيط خلفي حتى لا تتجمد الواجهة
            out = await asyncio.to_thread(explain_result, item)
            explanation = out["explanation"]
            analysis_holder.controls = build_explanation_controls(explanation, close_analysis)
            analysis_holder.visible = True
            main_view.visible = False
            if explanation.get("needs_fetch"):
                status_text.value = "الحالة: تعذرت قراءة ملف النتيجة"
            else:
                status_text.value = "الحالة: تم تحليل النتيجة"
        except Exception as exc:
            status_text.value = f"الحالة: تعذر التحليل ({exc})"
        finally:
            analyze_button.disabled = False
            page.update()

    def on_analyze_click(e):
        if not current_link:
            return
        page.run_task(_analyze_async, current_link)

    async def _copy_async(value: str):
        try:
            if hasattr(page, "set_clipboard"):
                res = page.set_clipboard(value)
                if hasattr(res, "__await__"):
                    await res
                show_toast("تم نسخ الرابط إلى الحافظة", "#15803D")
                return
        except Exception:
            pass

        try:
            await page.clipboard.set(value)
            show_toast("تم نسخ الرابط إلى الحافظة", "#15803D")
        except Exception:
            show_toast("تعذر الوصول إلى الحافظة في هذا الإصدار", "#B91C1C")

    def on_copy_click(e):
        if not current_link:
            return
        status_text.value = "الحالة: جاري نسخ الرابط..."
        page.update()
        page.run_task(_copy_async, current_link)

    def on_open_click(e):
        if not is_valid_url(current_link):
            return
        status_text.value = "الحالة: جاري فتح الرابط..."
        page.update()
        page.run_task(_open_url_async, current_link)

    def on_scan_click(e):
        status_text.value = "الحالة: جاري تشغيل الكاميرا..."
        page.update()
        if use_inapp:
            page.run_task(_open_scanner_inapp)
        else:
            page.run_task(_open_url_async, scanner_url)

    scan_button = ft.Button(
        content=ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.QR_CODE_SCANNER, color="#FFFFFF"),
                ft.Text(
                    "مسح كود QR",
                    color="#FFFFFF",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                ),
            ],
        ),
        width=float("inf"),
        height=54,
        bgcolor="#0F4C81",
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
        on_click=on_scan_click,
    )

    analyze_button = ft.Button(
        content=ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.INSIGHTS, color="#FFFFFF"),
                ft.Text(
                    "تحليل نتيجة التحليل (شرح مبسّط)",
                    color="#FFFFFF",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                ),
            ],
        ),
        width=float("inf"),
        height=50,
        bgcolor="#15803D",
        disabled=True,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
        on_click=on_analyze_click,
    )

    copy_button = ft.Button(
        content=ft.Row(
            tight=True,
            spacing=6,
            controls=[
                ft.Icon(ft.Icons.COPY, color="#FFFFFF"),
                ft.Text("نسخ الرابط", color="#FFFFFF"),
            ],
        ),
        disabled=True,
        bgcolor="#0F4C81",
        on_click=on_copy_click,
    )

    open_button = ft.OutlinedButton(
        content=ft.Row(
            tight=True,
            spacing=6,
            controls=[
                ft.Icon(ft.Icons.OPEN_IN_BROWSER, color="#0F4C81"),
                ft.Text("فتح الرابط", color="#0F4C81"),
            ],
        ),
        disabled=True,
        style=ft.ButtonStyle(
            color="#0F4C81",
            side=ft.BorderSide(1.5, "#0F4C81"),
        ),
        on_click=on_open_click,
    )

    test_input = ft.TextField(
        label="اختبار رابط سريع (اختياري)",
        hint_text="https://example.com",
        border=ft.InputBorder.OUTLINE,
        text_size=14,
        on_change=lambda e: set_scanned_link(e.control.value)
        if (e.control.value or "").strip()
        else None,
    )

    result_card = ft.Container(
        bgcolor="#FFFFFF",
        border_radius=12,
        padding=18,
        border=ft.Border.all(1.5, "#CBD5E1"),
        content=ft.Column(
            spacing=14,
            controls=[
                status_text,
                ft.Text(
                    "الرابط الناتج",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color="#0F172A",
                ),
                ft.Container(
                    bgcolor="#F8FAFC",
                    padding=12,
                    border_radius=8,
                    border=ft.Border.all(1, "#E2E8F0"),
                    content=link_text,
                ),
                ft.Row(
                    spacing=10,
                    controls=[copy_button, open_button],
                ),
                analyze_button,
                ft.Divider(color="#E2E8F0"),
                test_input,
            ],
        ),
    )

    main_view = ft.Column(
        spacing=16,
        expand=True,
        controls=[scan_button, result_card],
    )

    scanner_holder = ft.Column(
        spacing=8,
        expand=True,
        visible=False,
    )

    analysis_holder = ft.Column(
        spacing=12,
        expand=True,
        visible=False,
        scroll=ft.ScrollMode.AUTO,
    )

    page.add(
        ft.AppBar(
            title=ft.Text("ماسح كود QR", color="#FFFFFF", weight=ft.FontWeight.BOLD),
            bgcolor="#0F4C81",
            center_title=True,
        ),
        main_view,
        scanner_holder,
        analysis_holder,
    )


if __name__ == "__main__":
    ft.run(main)
