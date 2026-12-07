from nicegui import ui


@ui.page("/accounts")
def accounts_page():
    # Center the account screen
    with ui.column().classes("w-full items-center"):
        with ui.card().classes("w-96 p-6 mt-16"):
            ui.label("FIN Accounts").classes("text-2xl font-bold")
            ui.label("Login or create a new account.")

            # Create the Login and Create Account tabs
            with ui.tabs().classes("w-full") as tabs:
                login_tab = ui.tab("Login")
                create_tab = ui.tab("Create Account")

            with ui.tab_panels(
                tabs,
                value=login_tab,
            ).classes("w-full"):

                # Login section
                with ui.tab_panel(login_tab):
                    login_username = ui.input(
                        "Username"
                    ).classes("w-full")

                    login_password = ui.input(
                        "Password",
                        password=True,
                        password_toggle_button=True,
                    ).classes("w-full")

                    login_message = ui.label("")

                    def handle_login():
                        username = (login_username.value or "").strip()
                        password = login_password.value or ""

                        if not username or not password:
                            login_message.set_text(
                                "Enter your username and password."
                            )
                            login_message.classes(
                                replace="text-red-600"
                            )
                            return

                        # Neon verification will be added next
                        login_message.set_text(
                            "Login information ready for verification."
                        )
                        login_message.classes(
                            replace="text-green-600"
                        )

                    ui.button(
                        "Login",
                        on_click=handle_login,
                    ).classes("w-full")

                # Create Account section
                with ui.tab_panel(create_tab):
                    create_username = ui.input(
                        "Username"
                    ).classes("w-full")

                    create_email = ui.input(
                        "Email"
                    ).classes("w-full")

                    create_password = ui.input(
                        "Password",
                        password=True,
                        password_toggle_button=True,
                    ).classes("w-full")

                    confirm_password = ui.input(
                        "Confirm Password",
                        password=True,
                        password_toggle_button=True,
                    ).classes("w-full")

                    create_message = ui.label("")

                    def handle_create_account():
                        username = (
                            create_username.value or ""
                        ).strip()
                        email = (
                            create_email.value or ""
                        ).strip()
                        password = create_password.value or ""
                        confirmation = (
                            confirm_password.value or ""
                        )

                        if not username or not email or not password:
                            create_message.set_text(
                                "Complete every account field."
                            )
                            create_message.classes(
                                replace="text-red-600"
                            )
                            return

                        if password != confirmation:
                            create_message.set_text(
                                "Passwords do not match."
                            )
                            create_message.classes(
                                replace="text-red-600"
                            )
                            return

                        # Neon account saving will be added next
                        create_message.set_text(
                            "Account information ready to save."
                        )
                        create_message.classes(
                            replace="text-green-600"
                        )

                    ui.button(
                        "Create Account",
                        on_click=handle_create_account,
                    ).classes("w-full")


if __name__ == "__main__":
    ui.run(
        host="127.0.0.1",
        port=8081,
        reload=False,
    )