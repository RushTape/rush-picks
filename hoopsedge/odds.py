def decimal_to_implied(d):return 1.0/d
def devig_two_way(d_home,d_away):
    a,b=1/d_home,1/d_away;s=a+b
    return a/s,b/s
def overround(d_home,d_away):return 1/d_home+1/d_away-1
def consensus(books):
    """books: list of (home_decimal, away_decimal). Returns de-vigged home prob averaged across books."""
    ps=[devig_two_way(h,a)[0] for h,a in books if h>1 and a>1]
    return sum(ps)/len(ps) if ps else None
def blend(p_model,p_market,w_model=0.3):
    if p_market is None:return p_model
    return w_model*p_model+(1-w_model)*p_market
def edge(p_final,decimal_price):return p_final*decimal_price-1
def parlay(legs):
    """legs: list of (prob, decimal_price). Returns (true_prob, offered_decimal, ev_per_unit)."""
    p=1.0;d=1.0
    for pi,di in legs:p*=pi;d*=di
    return p,d,p*d-1
