# Instruments covered by Income Radar. Edit freely: (ticker, display name, market, type)
INCOME = [
    # Thai dividend stocks (SET)
    ("PTT.BK", "PTT", "TH", "หุ้น"), ("ADVANC.BK", "ADVANC", "TH", "หุ้น"), ("SCC.BK", "SCC", "TH", "หุ้น"),
    ("KBANK.BK", "KBANK", "TH", "หุ้น"), ("SCB.BK", "SCB", "TH", "หุ้น"), ("BBL.BK", "BBL", "TH", "หุ้น"),
    ("KTB.BK", "KTB", "TH", "หุ้น"), ("TISCO.BK", "TISCO", "TH", "หุ้น"), ("KKP.BK", "KKP", "TH", "หุ้น"),
    ("TTB.BK", "TTB", "TH", "หุ้น"), ("LH.BK", "LH", "TH", "หุ้น"), ("AP.BK", "AP", "TH", "หุ้น"),
    ("SPALI.BK", "SPALI", "TH", "หุ้น"), ("INTUCH.BK", "INTUCH", "TH", "หุ้น"), ("EGCO.BK", "EGCO", "TH", "หุ้น"),
    ("RATCH.BK", "RATCH", "TH", "หุ้น"), ("CPALL.BK", "CPALL", "TH", "หุ้น"), ("BDMS.BK", "BDMS", "TH", "หุ้น"),
    ("PTTEP.BK", "PTTEP", "TH", "หุ้น"), ("TOP.BK", "TOP", "TH", "หุ้น"), ("BCP.BK", "BCP", "TH", "หุ้น"),
    ("TU.BK", "TU", "TH", "หุ้น"), ("MCS.BK", "MCS", "TH", "หุ้น"), ("TPIPP.BK", "TPIPP", "TH", "หุ้น"),
    # Thai infrastructure funds / REITs
    ("DIF.BK", "DIF", "TH", "กองทุนโครงสร้างพื้นฐาน"), ("TFFIF.BK", "TFFIF", "TH", "กองทุนโครงสร้างพื้นฐาน"),
    ("JASIF.BK", "JASIF", "TH", "กองทุนโครงสร้างพื้นฐาน"), ("CPNREIT.BK", "CPNREIT", "TH", "REIT"),
    ("WHART.BK", "WHART", "TH", "REIT"), ("FTREIT.BK", "FTREIT", "TH", "REIT"), ("LPF.BK", "LPF", "TH", "REIT"),
    # US dividend stocks / ETFs (several pay monthly)
    ("SCHD", "SCHD", "US", "ETF"), ("VYM", "VYM", "US", "ETF"), ("JEPI", "JEPI", "US", "ETF"),
    ("JEPQ", "JEPQ", "US", "ETF"), ("DIVO", "DIVO", "US", "ETF"), ("BND", "BND", "US", "ETF พันธบัตร"),
    ("O", "Realty Income", "US", "REIT"), ("MAIN", "Main Street", "US", "BDC"), ("STAG", "STAG", "US", "REIT"),
    ("KO", "Coca-Cola", "US", "หุ้น"), ("PEP", "PepsiCo", "US", "หุ้น"), ("JNJ", "J&J", "US", "หุ้น"),
    ("PG", "P&G", "US", "หุ้น"), ("VZ", "Verizon", "US", "หุ้น"), ("XOM", "Exxon", "US", "หุ้น"),
    ("ABBV", "AbbVie", "US", "หุ้น"), ("MO", "Altria", "US", "หุ้น"),
]

SIGNALS = [
    ("^SET.BK", "ดัชนี SET", "ดัชนี"), ("SPY", "S&P 500 (SPY)", "ดัชนี"), ("QQQ", "Nasdaq 100 (QQQ)", "ดัชนี"),
    ("EURUSD=X", "EURUSD", "ค่าเงิน"), ("GBPUSD=X", "GBPUSD", "ค่าเงิน"), ("USDJPY=X", "USDJPY", "ค่าเงิน"),
    ("AUDUSD=X", "AUDUSD", "ค่าเงิน"), ("USDTHB=X", "USDTHB", "ค่าเงิน"),
    ("GC=F", "ทองคำ", "สินค้าโภคภัณฑ์"), ("CL=F", "น้ำมันดิบ", "สินค้าโภคภัณฑ์"),
    ("BTC-USD", "Bitcoin", "คริปโต"), ("ETH-USD", "Ethereum", "คริปโต"),
    ("PTT.BK", "PTT", "หุ้นไทย"), ("ADVANC.BK", "ADVANC", "หุ้นไทย"), ("KBANK.BK", "KBANK", "หุ้นไทย"),
    ("CPALL.BK", "CPALL", "หุ้นไทย"), ("BDMS.BK", "BDMS", "หุ้นไทย"), ("AOT.BK", "AOT", "หุ้นไทย"),
    ("DELTA.BK", "DELTA", "หุ้นไทย"), ("GULF.BK", "GULF", "หุ้นไทย"),
    ("AAPL", "Apple", "หุ้น US"), ("MSFT", "Microsoft", "หุ้น US"), ("NVDA", "Nvidia", "หุ้น US"),
    ("AMZN", "Amazon", "หุ้น US"), ("GOOGL", "Alphabet", "หุ้น US"), ("META", "Meta", "หุ้น US"),
    ("JPM", "JPMorgan", "หุ้น US"), ("KO", "Coca-Cola", "หุ้น US"),
]
