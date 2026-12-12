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

    def show_toast(message: str, bg_color: str = "#0F4C81"):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(message, color="#FFFFFF"),
            bgcolor=bg_color,
        )
        page.snack_bar.open = True
        page.update()

    async def open_external_url(url: str):
        if not url:
            return
        if hasattr(page, "launch_url"):
            await page.launch_url(url)
        else:
            show_toast("تعذر فتح الرابط في هذا الإصدار من Flet", "#B91C1C")

    def copy_to_clipboard(value: str):
        if not value:
            return
        page.set_clipboard(value)
        show_toast("تم نسخ الرابط إلى الحافظة", "#15803D")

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
        on_click=lambda e: copy_to_clipboard(current_link),
    )

    async def on_open_click(e):
        if is_valid_url(current_link):
            await open_external_url(current_link)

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

    async def on_scan_click(e):
        show_toast("جاري فتح شاشة الكاميرا لمسح كود QR...")
        await open_external_url("/scanner.html")

    scan_button = ft.Button(
        content=ft.Row(
            tight=True,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.QR_CODE_SCANNER, color="#FFFFFF"),
                ft.Text("مسح كود QR", color="#FFFFFF", weight=ft.FontWeight.BOLD),
            ],
        ),
        height=54,
        bgcolor="#0F4C81",
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
        on_click=on_scan_click,
    )

    result_card = ft.Container(
        bgcolor="#FFFFFF",
        border_radius=12,
        padding=18,
        border=ft.Border.all(1.5, "#CBD5E1"),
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
                    border=ft.Border.all(1, "#E2E8F0"),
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
    ft.run(main, assets_dir="assets")