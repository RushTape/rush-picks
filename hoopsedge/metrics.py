import math
def brier(ps,ys):return sum((p-y)**2 for p,y in zip(ps,ys))/len(ps)
def logloss(ps,ys,eps=1e-9):
    return -sum(y*math.log(max(p,eps))+(1-y)*math.log(max(1-p,eps)) for p,y in zip(ps,ys))/len(ps)
def accuracy(ps,ys):return sum((p>.5)==(y==1) for p,y in zip(ps,ys))/len(ps)
def calibration(ps,ys,bins=10):
    out=[]
    for i in range(bins):
        lo,hi=i/bins,(i+1)/bins
        s=[(p,y) for p,y in zip(ps,ys) if lo<=p<hi or (i==bins-1 and p==1)]
        if s:out.append((lo,hi,len(s),sum(p for p,_ in s)/len(s),sum(y for _,y in s)/len(s)))
    return out
def clv(placed_decimal,closing_prob_devig):
    """Positive = you got a better price than the closing market. Uses de-vigged close."""
    return placed_decimal*closing_prob_devig-1
