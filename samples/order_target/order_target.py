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
目标订单示例

本示例演示如何使用 order_target_size、order_target_value 和 order_target_percent
方法来按目标数量、目标价值或目标百分比下单。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
from datetime import datetime

import backtrader as bt


class TheStrategy(bt.Strategy):
    """
    目标订单策略

    本策略松散地基于 Van K. Tharp 的书籍《通往财务自由之路》中的一些示例。
    逻辑如下：

      - 入场条件：
        - MACD.macd 线向上穿越 MACD.signal 线
        - 简单移动平均线在最近 x 个周期内呈下降趋势
          （当前值低于 x 个周期前的值）

     - 设置止损价格为收盘价减去 x 倍 ATR 值

     - 如果已持仓：

       - 检查当前收盘价是否跌破止损价格。如果是，则平仓。
       - 如果没有，且新止损价格高于当前止损价格，则更新止损价格
    """

    params = (
        ('use_target_size', False),
        ('use_target_value', False),
        ('use_target_percent', False),
    )

    def notify_order(self, order):
        if order.status == order.Completed:
            pass

        if not order.alive():
            self.order = None  # 表示没有待处理的订单

    def start(self):
        self.order = None  # 哨兵变量，避免在待处理订单上操作

    def next(self):
        dt = self.data.datetime.date()

        portfolio_value = self.broker.get_value()
        print('%04d - %s - 持仓数量:     %02d - 价值 %.2f' %
              (len(self), dt.isoformat(), self.position.size, portfolio_value))

        data_value = self.broker.get_value([self.data])

        if self.p.use_target_value:
            print('%04d - %s - 数据价值 %.2f' %
                  (len(self), dt.isoformat(), data_value))

        elif self.p.use_target_percent:
            port_perc = data_value / portfolio_value
            print('%04d - %s - 数据百分比 %.2f' %
                  (len(self), dt.isoformat(), port_perc))

        if self.order:
            return  # 待处理订单执行中

        size = dt.day
        if (dt.month % 2) == 0:
            size = 31 - size

        if self.p.use_target_size:
            target = size
            print('%04d - %s - 目标数量订单: %02d' %
                  (len(self), dt.isoformat(), size))

            self.order = self.order_target_size(target=size)

        elif self.p.use_target_value:
            value = size * 1000

            print('%04d - %s - 目标价值订单: %.2f' %
                  (len(self), dt.isoformat(), value))

            self.order = self.order_target_value(target=value)

        elif self.p.use_target_percent:
            percent = size / 100.0

            print('%04d - %s - 目标百分比订单: %.2f' %
                  (len(self), dt.isoformat(), percent))

            self.order = self.order_target_percent(target=percent)


def runstrat(args=None):
    args = parse_args(args)

    cerebro = bt.Cerebro()
    cerebro.broker.setcash(args.cash)

    dkwargs = dict()
    if args.fromdate is not None:
        dkwargs['fromdate'] = datetime.strptime(args.fromdate, '%Y-%m-%d')
    if args.todate is not None:
        dkwargs['todate'] = datetime.strptime(args.todate, '%Y-%m-%d')

    # data
    data = bt.feeds.YahooFinanceCSVData(dataname=args.data, **dkwargs)
    cerebro.adddata(data)

    # strategy
    cerebro.addstrategy(TheStrategy,
                        use_target_size=args.target_size,
                        use_target_value=args.target_value,
                        use_target_percent=args.target_percent)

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
        description='目标订单示例')

    parser.add_argument('--data', required=False,
                        default='../../datas/yhoo-1996-2015.txt',
                        help='要读取的数据文件')

    parser.add_argument('--fromdate', required=False,
                        default='2005-01-01',
                        help='开始日期，格式：YYYY-MM-DD')

    parser.add_argument('--todate', required=False,
                        default='2006-12-31',
                        help='结束日期，格式：YYYY-MM-DD')

    parser.add_argument('--cash', required=False, action='store',
                        type=float, default=1000000,
                        help='初始资金')

    pgroup = parser.add_mutually_exclusive_group(required=True)

    pgroup.add_argument('--target-size', required=False, action='store_true',
                        help='使用 order_target_size（目标数量订单）')

    pgroup.add_argument('--target-value', required=False, action='store_true',
                        help='使用 order_target_value（目标价值订单）')

    pgroup.add_argument('--target-percent', required=False,
                        action='store_true',
                        help='使用 order_target_percent（目标百分比订单）')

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
