# The CRM fork calls these old dotted paths. Spec 011 removes them with the fork.
from freepbx.api.call_log import create_call_log, update_call_log
from freepbx.api.softphone import get_sip_config

__all__ = ["create_call_log", "get_sip_config", "update_call_log"]
