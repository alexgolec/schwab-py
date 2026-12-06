import json

from schwab.orders.common import (
        OrderType, first_triggers_second, one_cancels_other)
from schwab.orders.equities import equity_buy_limit, equity_sell_limit

order = first_triggers_second(
    equity_buy_limit('GOOG', 1, '1310.00'),
    one_cancels_other(
        equity_sell_limit('GOOG', 1, '1400.00'),
        equity_sell_limit('GOOG', 1, '1240.00')
            .set_order_type(OrderType.STOP_LIMIT)
            .clear_price()
            .set_stop_price('1250.00')
    ))

spec = order.build()
assert spec['orderStrategyType'] == 'TRIGGER'
print(json.dumps(spec, indent=2))
