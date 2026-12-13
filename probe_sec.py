# One-off: which NAV query forms return data
import sec
P = "M0452_2546"
def n(**q):
    d = sec.get("/v2/fund/daily-info/nav", proj_id=P, page_size=100, **q)
    it = (d or {}).get("items") or []
    print(q, "->", None if d is None else len(it), (it[-1]["nav_date"], it[-1]["fund_class_name"]) if it else "", "cursor" if d and d.get("next_cursor") else "")
n(start_nav_date="2026-11-01", end_nav_date="2026-12-12")
n(start_nav_date="2026-11-29", end_nav_date="2026-12-13")
n(start_nav_date="2026-11-29", end_nav_date="2026-12-12")
n(start_nav_date="2026-11-29", end_nav_date="2026-12-11")
n(start_nav_date="2026-12-01", end_nav_date="2026-12-11")
n(start_nav_date="2026-11-29")
n(start_nav_date="2023-12-01", end_nav_date="2026-12-11")
n(start_nav_date="2026-11-01", end_nav_date="2026-12-12", fund_class_name="SCBDV")
n(start_nav_date="2026-11-29", end_nav_date="2026-12-12", fund_class_name="SCBDV")
