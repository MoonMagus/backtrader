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
Calmar 比率分析器测试示例

本示例演示如何使用 Calmar 分析器来计算策略的 Calmar 比率
（年化收益率与最大回撤的比值）。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)


import argparse
import datetime

import backtrader as bt


class St(bt.SignalStrategy):
    params = (
    )

    def __init__(self):
        ma1, ma2, = bt.ind.SMA(period=15), bt.ind.SMA(period=50)
        self.signal_add(bt.signal.SIGNAL_LONG, bt.ind.CrossOver(ma1, ma2))

    def next2(self):
        pass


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
    data0 = bt.feeds.YahooFinanceCSVData(dataname=args.data0, **kwargs)
    cerebro.adddata(data0)

    # Broker
    cerebro.broker = bt.brokers.BackBroker(**eval('dict(' + args.broker + ')'))

    cerebro.addanalyzer(bt.analyzers.Calmar)
    # Sizer
    cerebro.addsizer(bt.sizers.FixedSize, **eval('dict(' + args.sizer + ')'))

    # Strategy
    cerebro.addstrategy(St, **eval('dict(' + args.strat + ')'))

    # Execute
    st0 = cerebro.run(**eval('dict(' + args.cerebro + ')'))[0]
    i = 1
    for k, v in st0.analyzers.calmar.get_analysis().items():
        print(i, ': '.join((str(k), str(v))))
        i += 1

    if args.plot:  # Plot if requested to
        cerebro.plot(**eval('dict(' + args.plot + ')'))


def parse_args(pargs=None):
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description='Calmar 比率分析器示例'
    )

    parser.add_argument('--data0', default='../../datas/orcl-1995-2014.txt',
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
