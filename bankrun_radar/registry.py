"""Bank registry: FDIC certificate numbers verified against the FDIC
BankFind Institutions endpoint (api.fdic.gov/banks/Institutions).

Failed banks are the three large 2023 failures. Peers are surviving
US banks spanning money-centre, super-regional and the regional banks
that came under pressure in March 2023 but survived (Western Alliance,
PacWest, Zions, First Citizens, New York Community / Flagstar).
"""
BANKS = [
    # name, cert, failed (year) or None
    ("Silicon Valley Bank", 24735, 2023),
    ("Signature Bank", 57053, 2023),
    ("First Republic Bank", 59017, 2023),
    ("JPMorgan Chase Bank", 628, None),
    ("Bank of America", 3510, None),
    ("Wells Fargo Bank", 3511, None),
    ("Citibank", 7213, None),
    ("PNC Bank", 6384, None),
    ("Truist Bank", 9846, None),
    ("TD Bank", 18409, None),
    ("Fifth Third Bank", 6672, None),
    ("KeyBank", 17534, None),
    ("Comerica Bank", 983, None),
    ("M&T Bank", 588, None),
    ("Citizens Bank (RI)", 57957, None),
    ("Zions Bank", 2270, None),
    ("Western Alliance Bank", 57512, None),
    ("Pacific Western Bank (PacWest)", 24045, None),
    ("First Citizens Bank & Trust", 11063, None),
    ("Huntington National Bank", 6560, None),
    ("Regions Bank", 12368, None),
    ("Flagstar Bank (ex-NYCB)", 32541, None),
]
# Call-report quarters fetched for every bank. 20221231 is the last
# call report filed by all three failed banks before failure and is
# the primary scoring date; 20211231 gives deposit growth.
QUARTERS = ["20211231", "20220630", "20220930", "20221231"]
PRIMARY_QUARTER = "20221231"
BASELINE_QUARTER = "20211231"
