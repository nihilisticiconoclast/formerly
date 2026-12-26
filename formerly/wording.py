"""The words and phrases the reader knows.

Everything here came from reading the notices. If the reader meets a form of words it
doesn't know, this is the file to add it to.
"""

import re


def any_of(*patterns):
    return "(?:" + "|".join(patterns) + ")"


# ------------------------------------------------------------------------- what a name looks like
LITTLE = {"de", "la", "le", "du", "des", "von", "van", "der", "den", "dem", "zu", "zur", "di", "da", "dos", "del",
          "della", "ap", "ab", "ter", "ten", "st", "ben", "bin", "el", "al", "af", "av"}
PARTICLE = any_of(r"de\s+la", r"de\s+l['’]", r"von\s+der", r"von\s+dem", r"van\s+der", r"van\s+den", r"van\s+de",
                  "von", "van", "de", "du", "des", "der", "den", "zu", "zur", "di", "da", "dos", "del", "della", "la", "le",
                  "ter", "ten", "ap", "ab", "ben", "bin", "bar", "el", "al", "af", "av")
WORD = r"(?:[ODLMN]['’`]\s?)?(?:St\.\s?)?[A-ZÀ-ÖØ-ÞŒŠŽ][A-Za-zÀ-ÖØ-öø-ÿŒœŠšŽžŁłŃńŚśŻżĆć'’`\-]*\.?"
NAME = rf"(?:{PARTICLE}\s+)?{WORD}(?:\s+(?:{PARTICLE}\s+)?{WORD}){{0,7}}"
A_NAME = rf"(?-i:{NAME})"                       # capitals matter here even when the rest ignores them
QUOTE = r"[\"“”'‘’]*"

# Capitalised words that end a name, because the notice has moved on.
NOT_A_NAME = set(
    "and the in as at on by for from notice witness esquire spinster married feme femme solicitor solicitors signed "
    "which that such this with to also further whereas enrolled supreme judicature his her my we or dated deed "
    "hereby is was british subject mr mrs miss messrs clerk gentleman infant widow of a an her's now it wife "
    "gazette majesty majesty's forces h.m regulation regulations aforesaid respectively company no take".split())
# "formerly Captain in the Royal Engineers" and "formerly John Avenue" are not old names.
RANK = set(
    "captain lieutenant major colonel private sergeant corporal gunner sapper driver lance second acting flight "
    "squadron pilot leading able ordinary chief petty officer commander admiral general brigadier sister nurse "
    "temporary regimental company battery bombardier trooper aircraftman aircraftwoman midshipman cadet honorary "
    "sir lady lord doctor professor reverend rev member manager managing director trading carrying residing".split())
ADDRESS = set("road street avenue lane gardens crescent terrace square house grove park drive close villas".split())
INITIALS_AFTER = re.compile(r"(?:[A-Z]{1,3}\.){2,}[A-Z]?|LL\.\w\.?")            # M.B., F.R.C.S., R.N.V.R.

# ------------------------------------------------------- words that say which pile a name goes on
INSTEAD = any_of("lieu", "place", "stead", "substitution")
A_NAME_WORD = r"(?:(?:said|own|two|three|full|proper)\s+)*(?:(?:first|christian|fore|sur|family|last|middle)\s*-?\s*)?names?\b"
OLD = any_of(
    r"renounc\w*", r"relinquish\w*", r"abandon\w*", r"discontinu\w*", r"disclaim\w*",
    r"(?:in\s+(?:the\s+)?(?:lieu|place|stead|substitution|exchange)|instead|substitution)\s*,?\s+"
    r"(?:and\s+(?:in\s+)?substitution\s+)?(?:of|for)\b",                        # in lieu of, in substitution for
    "heretofore", "hitherto", "theretofore", "formerly", "previously", "lately", r"\blate(?=\s+(?:called|known|[A-Z]))",
    "registered",
    r"in\s+addition\s+(?:and\s+(?:\w+\s+){1,5})?to",
    rf"chang(?:e|ing)\s+(?:my|his|her|their|the)\s+(?={A_NAME_WORD}\s+of\b)",   # to change her said name of ...
    rf"(?:former|present|previous|original|late|then|old|existing|own|real)\s+(?=(?:and\s+\w+\s+)?{A_NAME_WORD})",
)
NEW = any_of(
    rf"in\s+(?:the\s+)?{INSTEAD}\s*,?\s+there(?:of|for|fore|to)\b",             # in lieu thereof
    r"assum(?!ed\s+name)\w*", r"adopt\w*", r"resum\w*", r"\btak(?:e|es|en|ing)\b", r"\btook\b",
    r"substitut(?:e|ed|es|ing)\b",
    "henceforth", "thenceforth", "thereafter", "hereafter", r"in\s+future",
    r"\bintend\w*", r"\bpropos\w*", r"\bdesir\w*", r"\bnow\s+(?:called|known)",
)
AND_OLD_BEFORE_NAME = re.compile(r"instead|in\b|substitution|heretofore|formerly|lately|late\b|theretofore")

# "name of", in all its forms. A first name is noted but never treated as a surname.
FULL = any_of(r"(?:first|christian|fore)\s*-?\s*(?:names?)?\s*(?:and|,)\s+(?:the\s+)?(?:said\s+|former\s+)?sur\s*-?\s*names?",
              r"names?\s+and\s+surnames?")
FORE = any_of(r"(?:(?:first|second|third|middle|christian|given|additional|extra)\s*-?\s*)+"
              r"(?<!additional\s)(?<!additional)(?<!extra\s)names?", r"fore\s*-?\s*names?")
SUR = any_of(r"(?:additional\s+)?(?:sur|family|last)\s*-?\s*names?", "patronymic")
STEP = re.compile(
    rf"(?P<new>{NEW})|(?P<old>{OLD})"
    rf"|(?:(?P<full>{FULL})|(?P<fore>{FORE})|(?P<sur>{SUR})|(?P<plain>\bnames?))"
    rf"(?:\s+respectively)?(?:\s+only)?[\s,:]*(?:\bof\b|\bas\b|\bbeing\b)?[\s,:]*{QUOTE}\s*(?P<named>{A_NAME})?"
    rf"|(?P<direct>\bcalled|\bknown(?:\s+\w+)?\s+as|\bdescribed\s+as|\bthat\s+of)\s*,?\s*{QUOTE}\s*(?P<named2>{A_NAME})",
    re.I)
STRAIGHT_AFTER = re.compile(rf"\s*,?\s*(?:the\s+said\s+)?{QUOTE}\s*(?P<named>{A_NAME})")
FIRST_NAMES = re.compile(r"[^.;]{0,60}?\b(?:first|christian|fore|middle|second|third|given)\s*-?\s*names?", re.I)
AS_A_FIRST_NAME = re.compile(r"\s+as\s+(?:a|his|her|my|an)\s+(?:additional\s+)?(?:first|christian|fore|middle)", re.I)
TAKEN_FOR = re.compile(rf"\W{{0,3}}\s*(?:only\s+)?(?:in\s+(?:the\s+)?{INSTEAD}|instead)\b(?!\s+there)", re.I)
CHANGED_TO = re.compile(                                                        # to change my name (from A) to B
    r"\bchang\w+\s+(?:of\s+)?(?:my\s+|his\s+|her\s+|their\s+|the\s+)?(?:said\s+|present\s+)?(?:sur)?names?\s+"
    rf"(?:(?:from|of)\s+(?:the\s+said\s+|that\s+of\s+)?[\"“]?(?P<old>{A_NAME})[\"”]?\s+)?(?:by\s+deed(?:\s+poll)?\s+)?"
    rf"to\s+(?:that\s+of\s+|the\s+name\s+of\s+)?[\"“]?(?P<new>{A_NAME})", re.I)
KEPT_NAME = re.compile(rf"names?\s+(?:of\s+)?[\"“]?({A_NAME})", re.I)
GOES_LAST = re.compile(r"\bafter\b|last\s+and\s+principal", re.I)
ASIDE = re.compile(                                                             # Cuthbert (formerly Egbert) Plum
    r"(?<=[A-Za-z])\s*\((?:or|otherwise|formerly|also|commonly|sometimes|alias|known|spelt|registered)\b[^()]{0,60}\)\s*(?=[A-Z])")
NOT_YET_DONE = re.compile(                                                      # the 21-day notices of the Second World War
    r"\b(?:intend|propos)\w*\b.{0,160}\b(?:expir|days\b|publication)|\b(?:expir\w+|days)\b.{0,160}\bintend", re.I)

# --------------------------------------------------------- whether it is a change of name at all
ACT = re.compile(any_of(
    "renounc", "relinquish", "abandon", "discontinu", r"assum(?!ed\s+name)", "adopt", r"resum(?:e|ed|ing)\b",
    r"licen[cs]e\s+and\s+authority", r"chang\w+\s+(?:of\s+|(?:my|his|her|their|the)\s+)?(?:sur)?name",
    r"intend\w*", r"propos\w*", r"deed\s*-?\s*poll", r"deed\s+dated",
    r"\b(?:my|his|her|their)\s+(?:said\s+)?former\s+(?:sur)?names?\b", r"\b(?:heretofore|hitherto)\W+(?:called|known)"), re.I)
SOMETHING_ELSE = re.compile(any_of(                                             # bankrupts, companies, ships, gas bills
    r"receiving\s+order", r"date\s+of\s+filing", r"no\.?\s+of\s+matter", "debtor", r"trustee['’]s\s+name", "liquidator",
    "petition", r"borrowing\s+powers", r"name\s+of\s+(?:the\s+)?company", r"partnership\s+heretofore",
    r"name\s+(?:or|and)\s+style", r"style\s+or\s+(?:firm|name)", r"act\s+under\s+the\s+above\s+name", r"merchant\s+shipping"), re.I)
SUCH_CHANGE = re.compile(r"such\s+(?:intended\s+)?(?:change|assumption)|name\s+is\s+(?:formally\s+)?(?:declared|evidenced)", re.I)

# ------------------------------------------------------------- who it is, and how they are described
CAPITALS = re.compile(
    r"(?<![A-Za-z.])(?:(?:DE|LA|DU|VON|VAN|DER|LE|DI|MAC|MC|Mc|Mac|de|von|van|der|la|le|du|di)[\s\-]?)*[A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'’`\-]+"
    r"(?:\s+(?:(?:de|la|du|von|van|der|le|di|zu)\s+)*(?:Mc|Mac-?|O['’]|D['’])?[A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'’`\-]*\.?(?![a-z]))+")
NOT_CAPITALS = re.compile(r"NOTICE|GAZETTE|DEED|MAJESTY|FORCES|ROYAL|COURT|LIST|ORDER|KING\b|QUEEN\b|LONDON|LIMITED|^WE\b|^I\s+\w+$|\bRE\b")
IN_SMALL_LETTERS = re.compile(                                                  # some printers did not use capitals
    r"(?:\bthat,?\s+(?:I,?\s+)?|^\W*I\W{0,3}\s*|\b19\d\d,?\s+(?:I,?\s+)?|\bunto\s+|\bbehalf\s+of\s+)"
    rf"(?:(?:Mrs?|Miss|Messrs)\.?\s+)?(?P<name>{A_NAME})")
CHILD_IS_NEXT = re.compile(r"(?:guardian|mother|father|parent|son|daughter|child|behalf)\W+(?:of\W+)?(?:the\s+said\s+)?$", re.I)
CHILD = re.compile(r"\bguardian\b|\ban\s+infant\b|\binfant\s+(?:son|daughter|child)\b|\ba\s+minor\b"
                   r"|\bon\s+behalf\s+of\s+(?:my|his|her)\s+(?:son|daughter|child)", re.I)
AND_SELF = re.compile(r"\b(?:for|behalf\s+of)\s+(?:him|her|my|them)self|\bown\s+behalf|\bour\s+behalf", re.I)
HIMSELF = re.compile(r"\bhimself\b", re.I)
SOMEONE_ELSE_NEXT = re.compile(r"\bfor\s+(?:her|my)self|\bbehalf\b|\bhis\s+wife\b", re.I)
DESCRIBED = (                                                                   # the first that fits wins
    ("divorced", re.compile(r"divorc|formerly\s+(?:the\s+)?wife\s+of|marriage\s+(?:\w+\s+){0,6}dissol", re.I)),
    ("single woman", re.compile(r"\bspinster|\bfem+e?\s*-?\s*sole|\bsingle\s+woman", re.I)),
    ("widow", re.compile(r"\bwidow\b", re.I)),
    ("wife", re.compile(r"\bmarried\s+woman|\bwife\s+of\b|\bthe\s+wife\b", re.I)),
)
NATURALISED = re.compile(r"naturali[sz]", re.I)
