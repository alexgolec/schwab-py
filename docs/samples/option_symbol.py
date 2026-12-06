# docs-sample-start
import datetime

from schwab.orders.options import OptionSymbol

symbol = OptionSymbol(
    'TSLA', datetime.date(year=2030, month=11, day=20), 'P', '1360').build()
# docs-sample-end

print(symbol)
