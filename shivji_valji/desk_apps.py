"""Apps-screen permission for the personal desktop apps."""
import frappe


def user_desk_permission():
	return "User Desk" in frappe.get_roles()


def boot_session(bootinfo):
	"""Add the User Desk tile to the apps screen and the app switcher, for users who hold the role."""
	if not user_desk_permission():
		return
	base = next((a for a in bootinfo.get("app_data") or [] if a.get("app_name") == "shivji_valji"), None)
	if not base:
		return
	tile = dict(base)
	tile.update(app_name="user_desk", app_title="User Desk", app_logo_url="/assets/shivji_valji/images/user-desk-v2.svg",
		app_route="/desk/user-desk", desk_route="", dock=[], on_apps_screen=True, sequence_id=101)
	bootinfo.app_data.append(tile)
