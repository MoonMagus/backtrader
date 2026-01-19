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
佣金方案示例

本示例演示如何配置不同的佣金方案，包括百分比佣金、固定佣金、
期货保证金等设置。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import datetime

import backtrader as bt
import backtrader.feeds as btfeeds
import backtrader.indicators as btind


class SMACrossOver(bt.Strategy):
    params = (
        ('stake', 1),
        ('period', 30),
    )

    def log(self, txt, dt=None):
        """策略的日志记录函数"""
        dt = dt or self.datas[0].datetime.date(0)
        print('%s, %s' % (dt.isoformat(), txt))

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            # 买卖订单已提交/被经纪商接受 - 无需操作
            return

        # 检查订单是否已完成
        # 注意：如果资金不足，经纪商可能会拒绝订单
        if order.status in [order.Completed, order.Canceled, order.Margin]:
            if order.isbuy():
                self.log(
                    '买入执行, 价格: %.2f, 成本: %.2f, 佣金 %.2f' %
                    (order.executed.price,
                     order.executed.value,
                     order.executed.comm))
            else:  # 卖出
                self.log('卖出执行, 价格: %.2f, 成本: %.2f, 佣金 %.2f' %
                         (order.executed.price,
                          order.executed.value,
                          order.executed.comm))

    def notify_trade(self, trade):
        if trade.isclosed:
            self.log('交易盈亏, 毛利 %.2f, 净利 %.2f' %
                     (trade.pnl, trade.pnlcomm))

    def __init__(self):
        sma = btind.SMA(self.data, period=self.p.period)
        # > 0 向上穿越 / < 0 向下穿越
        self.buysell_sig = btind.CrossOver(self.data, sma)

    def next(self):
        if self.buysell_sig > 0:
            self.log('创建买单, %.2f' % self.data.close[0])
            self.buy(size=self.p.stake)  # 保存订单引用以避免重复下单

        elif self.position and self.buysell_sig < 0:
            self.log('创建卖单, %.2f' % self.data.close[0])
            self.sell(size=self.p.stake)


def runstrategy():
    args = parse_args()

    # 创建 cerebro 引擎
    cerebro = bt.Cerebro()

    # 从参数获取日期
    fromdate = datetime.datetime.strptime(args.fromdate, '%Y-%m-%d')
    todate = datetime.datetime.strptime(args.todate, '%Y-%m-%d')

    # 创建数据源
    data = btfeeds.BacktraderCSVData(
        dataname=args.data,
        fromdate=fromdate,
        todate=todate)

    # 将数据添加到 cerebro
    cerebro.adddata(data)

    # 添加策略
    cerebro.addstrategy(SMACrossOver, period=args.period, stake=args.stake)

    # 设置初始资金
    cerebro.broker.setcash(args.cash)

    commtypes = dict(
        none=None,
        perc=bt.CommInfoBase.COMM_PERC,
        fixed=bt.CommInfoBase.COMM_FIXED)

    # 设置佣金 - 仅股票类型，每笔操作收取
    cerebro.broker.setcommission(commission=args.comm,
                                 mult=args.mult,
                                 margin=args.margin,
                                 percabs=not args.percrel,
                                 commtype=commtypes[args.commtype],
                                 stocklike=args.stocklike)

    # 运行回测
    cerebro.run()

    # 如果请求则绘图
    if args.plot:
        cerebro.plot(numfigs=args.numfigs, volume=False)


def parse_args():
    parser = argparse.ArgumentParser(
        description='佣金方案示例',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,)

    parser.add_argument('--data', '-d',
                        default='../../datas/2006-day-001.txt',
                        help='添加到系统的数据文件')

    parser.add_argument('--fromdate', '-f',
                        default='2006-01-01',
                        help='开始日期，格式：YYYY-MM-DD')

    parser.add_argument('--todate', '-t',
                        default='2006-12-31',
                        help='结束日期，格式：YYYY-MM-DD')

    parser.add_argument('--stake', default=1, type=int,
                        help='每笔操作的交易数量')

    parser.add_argument('--period', default=30, type=int,
                        help='简单移动平均线的周期')

    parser.add_argument('--cash', default=10000.0, type=float,
                        help='初始资金')

    parser.add_argument('--comm', default=2.0, type=float,
                        help='操作佣金因子，可以是百分比或每单位绝对值')

    parser.add_argument('--mult', default=10, type=int,
                        help='操作计算的乘数')

    parser.add_argument('--margin', default=2000.0, type=float,
                        help='期货类操作的保证金')

    parser.add_argument('--commtype', required=False, default='none',
                        choices=['none', 'perc', 'fixed'],
                        help='佣金类型 - 选择 none 使用旧版 CommissionInfo 行为')

    parser.add_argument('--stocklike', required=False, action='store_true',
                        help='操作是针对股票类资产还是期货类资产')

    parser.add_argument('--percrel', required=False, action='store_true',
                        help='百分比是相对值 xx% 还是绝对值 0.xx')

    parser.add_argument('--plot', '-p', action='store_true',
                        help='绘制数据图表')

    parser.add_argument('--numfigs', '-n', default=1,
                        help='使用的图表数量')

    return parser.parse_args()


if __name__ == '__main__':
    runstrategy()
