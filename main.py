from pathlib import Path
import re
import webbrowser
import flet as ft


def is_valid_url(text: str) -> bool:
    pattern = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)
    return bool(pattern.match(text.strip()))


def get_local_scanner_uri() -> str:
    scanner_path = Path(__file__).resolve().parent / "assets" / "scanner.html"
    if scanner_path.exists():
        return scanner_path.as_uri()
    return "/scanner.html"


def main(page: ft.Page):
    page.title = "ماسح كود QR"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F1F5F9"
    page.padding = 20

    current_link = ""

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
        status_text.value = (
            "الحالة: تم التقاط رابط صالح"
            if is_valid_url(cleaned)
            else "الحالة: تم التقاط نص"
        )
        page.update()

    async def _open_url_async(target: str):
        try:
            if hasattr(page, "launch_url"):
                res = page.launch_url(target)
                if hasattr(res, "__await__"):
                    await res
                return
        except Exception:
            pass

        try:
            webbrowser.open(target)
        except Exception as exc:
            status_text.value = f"الحالة: تعذر الفتح ({exc})"
            page.update()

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
        scanner_target = get_local_scanner_uri()
        status_text.value = "الحالة: تم الضغط على زر المسح — جاري فتح الكاميرا..."
        page.update()
        page.run_task(_open_url_async, scanner_target)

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
        border_color="#64748B",
        focused_border_color="#0F4C81",
        text_size=14,
        on_change=lambda e: set_scanned_link(e.control.value) if (e.control.value or "").strip() else None,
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
                ft.Divider(color="#E2E8F0"),
                test_input,
            ],
        ),
    )

    page.add(
        ft.AppBar(
            title=ft.Text("ماسح كود QR", color="#FFFFFF", weight=ft.FontWeight.BOLD),
            bgcolor="#0F4C81",
            center_title=True,
        ),
        ft.Column(
            spacing=16,
            expand=True,
            controls=[scan_button, result_card],
        ),
    )


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")