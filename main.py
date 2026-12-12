import re
import flet as ft


def is_valid_url(text: str) -> bool:
    pattern = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)
    return bool(pattern.match(text.strip()))


def main(page: ft.Page):
    page.title = "ماسح كود QR"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F1F5F9"
    page.padding = 20

    current_link = ""

    link_text = ft.Text(
        value="لم يتم مسح أي رابط بعد.",
        size=15,
        color="#0F172A",
        selectable=True,
    )

    copy_button = ft.ElevatedButton(
        text="نسخ الرابط",
        icon=ft.Icons.COPY,
        disabled=True,
        bgcolor="#0F4C81",
        color="#FFFFFF",
        on_click=lambda e: copy_to_clipboard(current_link),
    )

    open_button = ft.OutlinedButton(
        text="فتح الرابط",
        icon=ft.Icons.OPEN_IN_BROWSER,
        disabled=True,
        style=ft.ButtonStyle(
            color="#0F4C81",
            side=ft.BorderSide(1.5, "#0F4C81"),
        ),
        on_click=lambda e: page.launch_url(current_link) if is_valid_url(current_link) else None,
    )

    def show_toast(message: str, bg_color: str = "#0F4C81"):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(message, color="#FFFFFF"),
            bgcolor=bg_color,
        )
        page.snack_bar.open = True
        page.update()

    def copy_to_clipboard(value: str):
        if not value:
            return
        page.set_clipboard(value)
        show_toast("تم نسخ الرابط إلى الحافظة", "#15803D")

    def apply_scanned_link(raw_text: str):
        nonlocal current_link
        cleaned = (raw_text or "").strip()
        if not cleaned:
            return
        current_link = cleaned
        link_text.value = cleaned
        copy_button.disabled = False
        open_button.disabled = not is_valid_url(cleaned)
        page.update()

    def on_scan_click(e):
        # فتح صفحة الكاميرا المرفقة داخل المتصفح/التطبيق مع ضمان صلاحية الكاميرا
        page.launch_url("/scanner.html")
        show_toast("جاري فتح شاشة الكاميرا لمسح كود QR...")

    scan_button = ft.ElevatedButton(
        text="مسح كود QR",
        icon=ft.Icons.QR_CODE_SCANNER,
        height=54,
        bgcolor="#0F4C81",
        color="#FFFFFF",
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
        on_click=on_scan_click,
    )

    result_card = ft.Container(
        bgcolor="#FFFFFF",
        border_radius=12,
        padding=18,
        border=ft.border.all(1.5, "#CBD5E1"),
        content=ft.Column(
            spacing=14,
            controls=[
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
                    border=ft.border.all(1, "#E2E8F0"),
                    content=link_text,
                ),
                ft.Row(
                    spacing=10,
                    controls=[copy_button, open_button],
                ),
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
    ft.app(target=main, assets_dir="assets")
    