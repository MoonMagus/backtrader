#!/usr/bin/env python
# -*- coding: utf-8; py-indent-offset:4 -*-
###############################################################################
#
# 版权所有 (C) 2015-2023 Daniel Rodriguez
#
# 本程序为自由软件：您可以根据自由软件基金会发布的 GNU 通用公共许可证的条款
# 重新分发和/或修改它，可以选择使用许可证的第3版，或者（由您选择）任何更高版本。
#
# 本程序的发布是希望它能够有用，但不提供任何担保；甚至没有针对特定用途的
# 适销性或适用性的暗示担保。有关更多详细信息，请参阅 GNU 通用公共许可证。
#
# 您应该已经收到了随本程序一起提供的 GNU 通用公共许可证副本。
# 如果没有，请参阅 <http://www.gnu.org/licenses/>。
#
###############################################################################
"""
开盘价作弊模式示例

本示例演示如何使用 cheat_on_open 模式，允许在当前 K 线的开盘价执行订单，
而非等到下一根 K 线。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import datetime

import backtrader as bt


class St(bt.Strategy):
    params = dict(
        periods=[10, 30],
        matype=bt.ind.SMA,
    )

    def __init__(self):
        self.cheating = self.cerebro.p.cheat_on_open
        mas = [self.p.matype(period=x) for x in self.p.periods]
        self.signal = bt.ind.CrossOver(*mas)
        self.order = None

    def notify_order(self, order):
        if order.status != order.Completed:
            return

        self.order = None
        print('{} {} Executed at price {}'.format(
            bt.num2date(order.executed.dt).date(),
            'Buy' * order.isbuy() or 'Sell', order.executed.price)
        )

    def operate(self, fromopen):
        if self.order is not None:
            return
        if self.position:
            if self.signal < 0:
                self.order = self.close()
        elif self.signal > 0:
            print('{} Send Buy, fromopen {}, close {}'.format(
                self.data.datetime.date(),
                fromopen, self.data.close[0])
            )
            self.order = self.buy()

    def next(self):
        print('{} next, open {} close {}'.format(
            self.data.datetime.date(),
            self.data.open[0], self.data.close[0])
        )

        if self.cheating:
            return
        self.operate(fromopen=False)

    def next_open(self):
        if not self.cheating:
            return
        self.operate(fromopen=True)


def runstrat(args=None):
    args = parse_args(args)

    cerebro = bt.Cerebro()

    # Data feed kwargs
    kwargs = dict()

    # Parse from/to-date
    dtfmt, tmfmt = '%Y-%m-%d', 'T%H:%M:%S'
    for a, d in ((getattr(args, x), x) for x in ['fromdate', 'todate']):
        if a:
            strpfmt = dtfmt + tmfmt * ('T' in a)
            kwargs[d] = datetime.datetime.strptime(a, strpfmt)

    # Data feed
    data0 = bt.feeds.BacktraderCSVData(dataname=args.data0, **kwargs)
    cerebro.adddata(data0)

    # Broker
    cerebro.broker = bt.brokers.BackBroker(**eval('dict(' + args.broker + ')'))

    # Sizer
    cerebro.addsizer(bt.sizers.FixedSize, **eval('dict(' + args.sizer + ')'))

    # Strategy
    cerebro.addstrategy(St, **eval('dict(' + args.strat + ')'))

    # Execute
    cerebro.run(**eval('dict(' + args.cerebro + ')'))

    if args.plot:  # Plot if requested to
        cerebro.plot(**eval('dict(' + args.plot + ')'))


def parse_args(pargs=None):
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description='开盘价作弊模式示例'
    )

    parser.add_argument('--data0', default='../../datas/2005-2006-day-001.txt',
                        required=False, help='要读取的数据文件')

    # 日期默认值
    parser.add_argument('--fromdate', required=False, default='',
                        help='日期[时间]，格式：YYYY-MM-DD[THH:MM:SS]')

    parser.add_argument('--todate', required=False, default='',
                        help='日期[时间]，格式：YYYY-MM-DD[THH:MM:SS]')

    parser.add_argument('--cerebro', required=False, default='',
                        metavar='kwargs', help='参数，格式：key=value')

    parser.add_argument('--broker', required=False, default='',
                        metavar='kwargs', help='参数，格式：key=value')

    parser.add_argument('--sizer', required=False, default='',
                        metavar='kwargs', help='参数，格式：key=value')

    parser.add_argument('--strat', required=False, default='',
                        metavar='kwargs', help='参数，格式：key=value')

    parser.add_argument('--plot', required=False, default='',
                        nargs='?', const='{}',
                        metavar='kwargs', help='参数，格式：key=value')

    return parser.parse_args(pargs)


if __name__ == '__main__':
    runstrat()
