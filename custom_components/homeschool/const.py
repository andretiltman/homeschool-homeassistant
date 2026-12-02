"""Constants for the HomeSchool integration."""

from datetime import timedelta

DOMAIN = "homeschool"
CONF_API_KEY = "api_key"
CONF_PEOPLE = "people"
UPDATE_INTERVAL = timedelta(seconds=60)

STATUS_TODO = "Todo"
STATUS_PENDING = "Pending"
STATUS_APPROVED = "Approved"
STATUS_REJECTED = "Rejected"
