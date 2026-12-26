"""Character n-gram field classifier and label/value linking for OCR layouts.

A small supervised TF-IDF nearest-neighbour classifier, fitted once from the
example labels below. No private examples are used to update this model.
"""
from collections import Counter
from functools import lru_cache
import math
import re
import unicodedata

LABELS = {
    "login": "workspace login|account handle|workspace handle|school login|student login|sign-in handle",
    "organization": "employer|current employer|employer name|employing organization|workplace|place of employment|employing company|school attended|current school|university name",
    "person": "full name|first name|last name|family name|given name|legal name|display name|employee name|account holder|patient name|student name|customer name|recipient name|contact name|cardholder name|applicant name|your name|name on card|beneficiary name",
    "address": "residential address|mailing address|street address|home address|shipping address|billing address|postal address|permanent address|delivery address|address line 1|address line 2|current address",
    "identifier": "account number|bank account number|employee id|customer ID|patient ID|student number|member ID|passport number|registration number|employee number|student id|tax ID|national ID|identification number|membership number|policy number|client ID|license number",
    "secret": "access token|private token|API key|client secret|secret key|API secret|application password|password|private key|secret token|auth token|recovery code|personal access token",
    "other": "profile|project name|application name|file name|version number|organization name|team name|company name|screen name|device name|user name|product name|repository name|domain name|network name|email address|IP address|MAC address|office name|phone number|mobile number|device ID|workspace ID|session length|privacy settings|operating system|notifications|account settings|change password|reset password|add address|security|developer settings|generate API key|API key settings|API key documentation|manage passwords|new password confirmation|username|department|shipping method"
}


def words(value):
    s = unicodedata.normalize("NFKC", value).lower()
    return ''.join(c for c in s if c.isalnum())


def features(s):
    t = "^"+words(s)+"$"
    return Counter(t[i:i+k] for k in (2,3,4) for i in range(len(t)-k+1))


def vector(f, weights):
    v = {k:n*weights.get(k, 4.0) for k,n in f.items()}
    norm = math.sqrt(sum(x*x for x in v.values())) or 1
    return {k:n/norm for k,n in v.items()}


@lru_cache(maxsize=1)
def fit():
    rows = [(kind, features(s)) for kind, labels in LABELS.items() for s in labels.split('|')]
    counts = Counter(k for _,f in rows for k in f)
    weights = {k:1+math.log((len(rows)+1)/(n+1)) for k,n in counts.items()}
    return weights, [(kind, vector(f, weights)) for kind,f in rows]


_ACCESS_LABEL = re.compile(
    r"(?:your|use|enter|the|useyour)?(?:sms|email|account|device)?"
    r"(?:(?:signin|login|security|auth(?:entication)?|verification|validation|"
    r"confirm(?:ation)?|2fa|mfa|twofactor(?:authentication)?|access|pass|onetime(?:login|verification)?)code|"
    r"onetimepassword|onetimepin|otp(?:code)?)(?:is)?", re.I)


def code_label(text):
    return bool(_ACCESS_LABEL.fullmatch(words(text)))


def inline_code(text):
    s = unicodedata.normalize('NFKC',text)
    for m in re.finditer(r"(?<!\d)\d(?:[\s-]?\d){3,7}(?![\s-]?\d)",s):
        prefix = s[:m.start()].strip()
        suffix = s[m.end():].strip()
        if code_label(prefix) or (not prefix and re.match(
                r"(?i)^is (?:your |the )?(?:one.time |sign.in |login |verification |security |two.factor |authentication |access )?(?:code|otp)\b",suffix)):
            return words(m.group())
    return None


def classify(label):
    if code_label(label):
        return "otp"
    # Regular prose can contain the words of a field label. Do not treat
    # instructions to edit a form as if they were the form itself.
    if re.search(r"(?i)^\s*(?:please\b|change\b|update\b|enter\b|edit\b|how\b|add\b|confirm\b)",label):
        return None
    if not 5 <= len(words(label)) <= 32:
        return None
    weights, rows = fit()
    v = vector(features(label), weights)
    scores = {}
    for kind,prototype in rows:
        similarity = sum(x*v.get(k,0) for k,x in prototype.items())
        scores[kind] = max(scores.get(kind,0), similarity)
    best, second = sorted(scores, key=scores.get, reverse=True)[:2]
    if best == 'other' or scores[best] < .63 or scores[best]-scores[second] < .14:
        return None
    return best


def possible(kind, s):
    s = s.strip()
    if not s or words(s) in {'save','edit','cancel','continue','copy','show','delete','none','unknown','settings','hidden'}:
        return False
    if re.match(r"(?i)^(your |enter |add |confirm |set |type |edit |please |choose |example|select |click |change |reset )", s):
        return False
    if kind=='otp':
        return bool(re.fullmatch(r"\d(?:[\s-]?\d){3,7}",unicodedata.normalize('NFKC',s)))
    if kind=='login':
        return bool(re.fullmatch(r"(?i)[\w.-]{3,30}[/\\][\w.-]{4,45}",s.replace(' ','')))
    if kind=='organization':
        return 3 <= len(s) <= 80 and any(c.isalpha() for c in s) and '@' not in s
    if kind=='person':
        return 3 <= len(s) <= 72 and any(c.isalpha() for c in s) and all(c.isalpha() or c in " -.'’" for c in s)
    if kind=='identifier':
        return 4 <= len(s) <= 56 and any(c.isdigit() for c in s) and '@' not in s
    if kind=='secret':
        return 6 <= len(s) <= 180 and (' ' not in s or any(c.isdigit() for c in s))
    return 6 <= len(s) <= 125 and '@' not in s and words(s) not in {
        'replyto','sendto','firstname','displayname','viewprofile','lastupdated',
        'contactsupport','learnmore','goback','savechanges','moreinformation'
    } and (' ' in s or any(c.isdigit() for c in s))


def contextual(items):
    """Return item indices and categories. Never persist content or typed phrases."""
    out={}
    labels=[classify(b[4]) for b in items]
    for i,(x,y,r,b,text,score) in enumerate(items):
        inline=re.split(r'[:=]', text, maxsplit=1)
        if len(inline)==2:
            kind=classify(inline[0])
            if kind and possible(kind,inline[1]):
                out[i]=kind
                continue
        kind=labels[i]
        if not kind or score < .55:
            continue
        options=[]
        for j,(a,t,u,v,s,conf) in enumerate(items):
            if i==j or conf<.45:
                continue
            same = a>=r-2 and a-r<220 and abs((y+b)-(t+v))<max(b-y,v-t)
            below = 0 <= t-b <= min(82,max(42,(b-y)*2.7)) and abs(a-x)<75
            if kind=="otp":
                below |= 0 <= t-b <= min(110,max(52,(b-y)*3)) and abs((a+u)-(x+r))<=145
                if not re.fullmatch(r"[\d\s-]+",s.strip()):
                    continue
            if same or below:
                cost = (a-r)*.6 if same else (t-b)+abs(a-x)*.6
                options.append((cost,j))
        if options:
            j=min(options)[1]
            if kind=='otp':
                # Some readers split widely spaced codes. Require adjacent,
                # aligned numeric runs under a specific authentication label.
                # When the second half is nearer the label than the first,
                # sweep left first to avoid hiding only half of the code.
                a,t,u,v,s,_=items[j]
                for k in sorted(range(len(items)),key=lambda k:-items[k][0]):
                    q,p,f,g,val,conf=items[k]
                    if (q<a and conf>=.5 and -2<=a-f<=38 and abs(p+g-t-v)<=max(v-t,12)
                        and val.strip().isdigit() and len(words(s))+len(val.strip())<=8):
                        a=q
                        s=val+s
                        j=k
                ids=[j]
                a,t,u,v,s,_=items[j]
                number=words(s)
                for k in sorted(range(len(items)),key=lambda k:items[k][0]):
                    q,p,f,g,val,conf=items[k]
                    if (k==j or conf<.5 or not -2<=q-u<=38 or abs(p+g-t-v)>max(v-t,12)
                        or not val.strip().isdigit() or len(number)+len(val.strip())>8):
                        continue
                    ids.append(k)
                    number+=val.strip()
                    u=f
                if 4<=len(number)<=8 and number.isdigit():
                    for k in ids:
                        out[k]='otp'
                continue
            if not labels[j] and possible(kind,items[j][4]):
                out[j]=kind
    return out
