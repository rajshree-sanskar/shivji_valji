import math

import frappe
from frappe.model.document import Document


def haversine(lat1, lng1, lat2, lng2):
	r = 6371
	p1, p2 = math.radians(lat1), math.radians(lat2)
	dphi, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
	a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
	return 2 * r * math.asin(math.sqrt(a))


class TargetCluster(Document):
	def validate(self):
		s = frappe.get_single("Shivji Valji Settings")
		if self.latitude and self.longitude:
			self.distance_from_yard_km = round(haversine(s.yard_lat, s.yard_lng, self.latitude, self.longitude))
