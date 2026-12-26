import os
def load(env=None):
    e=os.environ if env is None else env
    return dict(min_edge=float(e.get("MIN_EDGE",0.03)),w_model=float(e.get("W_MODEL",0.3)),max_picks=int(e.get("MAX_PICKS",6)),
        min_picks=int(e.get("MIN_PICKS",2)),max_gap=float(e.get("MAX_GAP",0.15)),stale_hours=float(e.get("STALE_HOURS",30)),site_env=e.get("SITE_ENV","dev"))
