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
信用利息示例

本示例演示如何配置和计算持仓的信用利息，包括多头和空头持仓的利息计算。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import collections
import datetime
import itertools

import backtrader as bt


class SMACrossOver(bt.Signal):
    params = (('p1', 10), ('p2', 30),)

    def __init__(self):
        sma1 = bt.indicators.SMA(period=self.p.p1)
        sma2 = bt.indicators.SMA(period=self.p.p2)
        self.lines.signal = bt.indicators.CrossOver(sma1, sma2)


class NoExit(bt.Signal):
    def next(self):
        self.lines.signal[0] = 0.0


class St(bt.SignalStrategy):
    opcounter = itertools.count(1)

    def notify_order(self, order):
        if order.status == bt.Order.Completed:
            t = ''
            t += '{:02d}'.format(next(self.opcounter))
            t += ' {}'.format(order.data.datetime.datetime())
            t += ' BUY ' * order.isbuy() or ' SELL'
            t += ' Size: {:+d} / Price: {:.2f}'
            print(t.format(order.executed.size, order.executed.price))

    def notify_trade(self, trade):
        if trade.isclosed:
            print('Trade closed with P&L: Gross {} Net {}'.format(
                trade.pnl, trade.pnlcomm))


def runstrat(args=None):
    args = parse_args(args)

    cerebro = bt.Cerebro()
    cerebro.broker.set_cash(args.cash)
    cerebro.broker.set_int2pnl(args.no_int2pnl)

    dkwargs = dict()
    if args.fromdate is not None:
        fromdate = datetime.datetime.strptime(args.fromdate, '%Y-%m-%d')
        dkwargs['fromdate'] = fromdate

    if args.todate is not None:
        todate = datetime.datetime.strptime(args.todate, '%Y-%m-%d')
        dkwargs['todate'] = todate

    # if dataset is None, args.data has been given
    data = bt.feeds.BacktraderCSVData(dataname=args.data, **dkwargs)
    cerebro.adddata(data)

    cerebro.signal_strategy(St)
    cerebro.addsizer(bt.sizers.FixedSize, stake=args.stake)

    sigtype = bt.signal.SIGNAL_LONGSHORT
    if args.long:
        sigtype = bt.signal.SIGNAL_LONG
    elif args.short:
        sigtype = bt.signal.SIGNAL_SHORT

    cerebro.add_signal(sigtype,
                       SMACrossOver, p1=args.period1, p2=args.period2)

    if args.no_exit:
        if args.long:
            cerebro.add_signal(bt.signal.SIGNAL_LONGEXIT, NoExit)
        elif args.short:
            cerebro.add_signal(bt.signal.SIGNAL_SHORTEXIT, NoExit)

    comminfo = bt.CommissionInfo(
        mult=args.mult,
        margin=args.margin,
        stocklike=args.stocklike,
        interest=args.interest,
        interest_long=args.interest_long)

    cerebro.broker.addcommissioninfo(comminfo)

    cerebro.run()
    if args.plot:
        pkwargs = dict(style='bar')
        if args.plot is not True:  # evals to True but is not True
            npkwargs = eval('dict(' + args.plot + ')')  # args were passed
            pkwargs.update(npkwargs)

        cerebro.plot(**pkwargs)


def parse_args(pargs=None):

    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description='信用利息示例')

    parser.add_argument('--data', required=False,
                        default='../../datas/2005-2006-day-001.txt',
                        help='要读取的数据文件')

    parser.add_argument('--fromdate', required=False, default=None,
                        help='开始日期，格式：YYYY-MM-DD')

    parser.add_argument('--todate', required=False, default=None,
                        help='结束日期，格式：YYYY-MM-DD')

    parser.add_argument('--cash', required=False, action='store',
                        type=float, default=50000,
                        help='初始资金')

    parser.add_argument('--period1', required=False, action='store',
                        type=int, default=10,
                        help='快速移动平均线周期')

    parser.add_argument('--period2', required=False, action='store',
                        type=int, default=30,
                        help='慢速移动平均线周期')

    parser.add_argument('--interest', required=False, action='store',
                        default=0.0, type=float,
                        help='启用信用利率')

    parser.add_argument('--no-int2pnl', required=False, action='store_false',
                        help='不将利息计入盈亏')

    parser.add_argument('--interest_long', required=False, action='store_true',
                        help='多头持仓的信用利率')

    pgroup = parser.add_mutually_exclusive_group()
    pgroup.add_argument('--long', required=False, action='store_true',
                        help='仅做多头策略')

    pgroup.add_argument('--short', required=False, action='store_true',
                        help='仅做空头策略')

    parser.add_argument('--no-exit', required=False, action='store_true',
                        help='第一个持仓不会被平仓')

    parser.add_argument('--stocklike', required=False, action='store_true',
                        help='将资产视为股票类')

    parser.add_argument('--margin', required=False, action='store',
                        default=0.0, type=float,
                        help='期货类工具的保证金')

    parser.add_argument('--mult', required=False, action='store',
                        default=1.0, type=float,
                        help='期货类工具的乘数')

    parser.add_argument('--stake', required=False, action='store',
                        default=10, type=int,
                        help='交易数量')

    # 绘图选项
    parser.add_argument('--plot', '-p', nargs='?', required=False,
                        metavar='kwargs', const=True,
                        help='绘制数据图表，可传递参数\n'
                             '\n'
                             '例如：\n'
                             '\n'
                             '  --plot style="candle"（绘制蜡烛图）\n')

    if pargs is not None:
        return parser.parse_args(pargs)

    return parser.parse_args()


if __name__ == '__main__':
    runstrat()
