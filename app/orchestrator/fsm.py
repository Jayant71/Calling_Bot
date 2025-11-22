import yaml
from typing import Dict, Any, List

ROLE_MAP = {
    "tele": "telesales",
    "sales": "telesales",
    "telesales": "telesales",
    "bd": "bd",
    "business": "bd",
    "biz": "bd",
    "account": "accounts",
    "accounts": "accounts",
    "excel": "data_entry",
    "data": "data_entry",
    "data entry": "data_entry",
    "back": "back_office",
    "office": "back_office",
    "back office": "back_office",
    "other": "other"
}

class DecisionTree:
    def __init__(self, tree: Dict[str, Any]):
        self.tree = tree
        self.states = tree.get("states", {})
        self.meta = tree.get("meta", {})
        self.skill_flows = tree.get("skill_flows", {})
        if "START" not in self.states:
            raise ValueError("Decision tree must have START state")

    def get_state(self, name: str) -> Dict[str, Any]:
        return self.states.get(name, {})

    def get_flow(self, role_key: str) -> List[Dict[str, Any]]:
        flow = self.skill_flows.get(role_key, {}).get("steps", [])
        if not flow:
            # fallback: empty flow -> go straight to DECIDE
            return []
        return flow

class CallFSM:
    """
    Role-aware FSM:
    1) START -> ASK_ROLE
    2) Load role-specific steps from decision tree.skill_flows[role]
    3) Iterate those steps ASK_SKILLS_role[i]
    4) DECIDE -> OFFER_SLOTS / SUGGEST_ALTERNATES / END_REJECT
    """
    def __init__(self, decision_tree: DecisionTree, locale="hi"):
        self.dt = decision_tree
        self.locale = locale if locale in self.dt.meta.get("locale_priority", ["hi","en"]) else "en"
        self.state = "START"
        self.context = {
            "role_preference": None,
            "skills": {},
            "_flow": [],
            "_idx": 0
        }

    def _say_for_step(self, step: Dict[str, Any]) -> str:
        say = step.get("say", {})
        return say.get(self.locale) or say.get("en") or ""

    def current_prompt(self) -> str:
        st = self.dt.get_state(self.state)
        say = st.get("say", {})
        return say.get(self.locale) or say.get("en") or ""

    def _normalize_yes(self, text: str) -> bool:
        norm = (text or "").strip().lower()
        return any(k in norm for k in ["y", "yes", "ha", "haan", "haan ji", "haanji"])

    def _map_role(self, text: str) -> str:
        norm = (text or "").strip().lower()
        for k, v in ROLE_MAP.items():
            if k in norm:
                return v
        return "other"

    def next(self, user_input: str) -> str:
        norm = (user_input or "").strip().lower()

        # START -> ASK_ROLE or END_POLITE
        if self.state == "START":
            if self._normalize_yes(norm):
                self.state = "ASK_ROLE"
            else:
                self.state = "END_POLITE"
            return self.current_prompt()

        # Capture role & load its flow
        if self.state == "ASK_ROLE":
            role = self._map_role(norm)
            self.context["role_preference"] = role
            flow = self.dt.get_flow(role)
            self.context["_flow"] = flow
            self.context["_idx"] = 0

            if not flow:
                # No questions for this role – jump to DECIDE
                self.state = "DECIDE"
                return self.current_prompt()
            else:
                self.state = f"ASK_SKILLS_{role}_0"
                return self._say_for_step(flow[0])

        # Iterate role-specific steps ASK_SKILLS_<role>_<i>
        if self.state.startswith("ASK_SKILLS_"):
            flow = self.context["_flow"]
            i = self.context["_idx"]
            # record answer for the previous ask (if i in range)
            # For first step we still record based on current state
            step = flow[i]
            ask_key = step.get("ask", f"q{i}")
            self.context["skills"][ask_key] = self._normalize_yes(norm)

            # advance
            i += 1
            if i < len(flow):
                self.context["_idx"] = i
                self.state = f"ASK_SKILLS_{self.context['role_preference']}_{i}"
                return self._say_for_step(flow[i])
            else:
                self.state = "DECIDE"
                return "Processing…"

        # DECIDE (very simple example; real logic is in /screenings)
        if self.state == "DECIDE":
            role = self.context["role_preference"]
            s = self.context["skills"]

            qualified = False
            if role == "telesales":
                qualified = s.get("english_hindi") and s.get("travel_ok")
            elif role == "bd":
                qualified = s.get("english_hindi") and s.get("basic_excel") and s.get("travel_ok")
            elif role == "accounts":
                qualified = s.get("basic_excel") and s.get("tally_or_gst")
            elif role == "data_entry":
                qualified = s.get("typing_speed") and s.get("basic_excel")
            elif role == "back_office":
                qualified = s.get("basic_excel") and s.get("english_basic")
            else:
                qualified = False

            if qualified:
                self.state = "OFFER_SLOTS"
            else:
                # simple redirect if only travel fails for field roles
                if not s.get("travel_ok") and role in ("telesales","bd"):
                    self.state = "SUGGEST_ALTERNATES"
                else:
                    self.state = "END_REJECT"
            return self.current_prompt()

        if self.state == "OFFER_SLOTS":
            self.state = "CONFIRM_SLOT"
            return "Slot selected, confirming…"

        if self.state == "CONFIRM_SLOT":
            return self.current_prompt()

        # Terminal states
        return self.current_prompt()
