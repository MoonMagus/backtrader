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
年度收益分析器示例

本示例演示如何使用 AnnualReturn、TimeReturn、SharpeRatio 等分析器
来评估策略的收益表现。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import datetime

# 以上导入可以移至独立模块
import backtrader as bt
import backtrader.feeds as btfeeds
import backtrader.indicators as btind
from backtrader.analyzers import (SQN, AnnualReturn, TimeReturn, SharpeRatio,
                                  TradeAnalyzer)


class LongShortStrategy(bt.Strategy):
    """
    多空策略

    当收盘价向上/向下穿越简单移动平均线时买入/卖出。
    通过设置参数 "onlylong" 为 True 可以变成纯多头策略。
    """
    params = dict(
        period=15,
        stake=1,
        printout=False,
        onlylong=False,
        csvcross=False,
    )

    def start(self):
        pass

    def stop(self):
        pass

    def log(self, txt, dt=None):
        if self.p.printout:
            dt = dt or self.data.datetime[0]
            dt = bt.num2date(dt)
            print('%s, %s' % (dt.isoformat(), txt))

    def __init__(self):
        # 控制交易操作入场
        self.orderid = None

        # 在数据上创建简单移动平均线
        sma = btind.MovAv.SMA(self.data, period=self.p.period)
        # 从收盘价和移动平均线创建交叉信号
        self.signal = btind.CrossOver(self.data.close, sma)
        self.signal.csv = self.p.csvcross

    def next(self):
        if self.orderid:
            return  # 如果有活跃订单，不允许新订单

        if self.signal > 0.0:  # 向上穿越
            if self.position:
                self.log('平空仓 , %.2f' % self.data.close[0])
                self.close()

            self.log('创建买单 , %.2f' % self.data.close[0])
            self.buy(size=self.p.stake)

        elif self.signal < 0.0:
            if self.position:
                self.log('平多仓 , %.2f' % self.data.close[0])
                self.close()

            if not self.p.onlylong:
                self.log('创建卖单 , %.2f' % self.data.close[0])
                self.sell(size=self.p.stake)

    def notify_order(self, order):
        if order.status in [bt.Order.Submitted, bt.Order.Accepted]:
            return  # 等待进一步通知

        if order.status == order.Completed:
            if order.isbuy():
                buytxt = '买入完成, %.2f' % order.executed.price
                self.log(buytxt, order.executed.dt)
            else:
                selltxt = '卖出完成, %.2f' % order.executed.price
                self.log(selltxt, order.executed.dt)

        elif order.status in [order.Expired, order.Canceled, order.Margin]:
            self.log('%s ,' % order.Status[order.status])
            pass  # 仅记录日志

        # 允许新订单
        self.orderid = None

    def notify_trade(self, trade):
        if trade.isclosed:
            self.log('交易盈亏, 毛利 %.2f, 净利 %.2f' %
                     (trade.pnl, trade.pnlcomm))

        elif trade.justopened:
            self.log('交易开仓, 数量 %2d' % trade.size)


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
    cerebro.addstrategy(LongShortStrategy,
                        period=args.period,
                        onlylong=args.onlylong,
                        csvcross=args.csvcross,
                        stake=args.stake)

    # 设置初始资金
    cerebro.broker.setcash(args.cash)

    # 设置佣金 - 仅股票类型，每笔操作收取
    cerebro.broker.setcommission(commission=args.comm,
                                 mult=args.mult,
                                 margin=args.margin)

    tframes = dict(
        days=bt.TimeFrame.Days,
        weeks=bt.TimeFrame.Weeks,
        months=bt.TimeFrame.Months,
        years=bt.TimeFrame.Years)

    # 添加分析器
    cerebro.addanalyzer(SQN)
    if args.legacyannual:
        cerebro.addanalyzer(AnnualReturn)
        cerebro.addanalyzer(SharpeRatio, legacyannual=True)
    else:
        cerebro.addanalyzer(TimeReturn, timeframe=tframes[args.tframe])
        cerebro.addanalyzer(SharpeRatio, timeframe=tframes[args.tframe])

    cerebro.addanalyzer(TradeAnalyzer)

    cerebro.addwriter(bt.WriterFile, csv=args.writercsv, rounding=4)

    # 运行回测
    cerebro.run()

    # 如果请求则绘图
    if args.plot:
        cerebro.plot(numfigs=args.numfigs, volume=False, zdown=False)


def parse_args():
    parser = argparse.ArgumentParser(description='时间收益分析器')

    parser.add_argument('--data', '-d',
                        default='../../datas/2005-2006-day-001.txt',
                        help='添加到系统的数据文件')

    parser.add_argument('--fromdate', '-f',
                        default='2005-01-01',
                        help='开始日期，格式：YYYY-MM-DD')

    parser.add_argument('--todate', '-t',
                        default='2006-12-31',
                        help='结束日期，格式：YYYY-MM-DD')

    parser.add_argument('--period', default=15, type=int,
                        help='简单移动平均线的周期')

    parser.add_argument('--onlylong', '-ol', action='store_true',
                        help='仅做多头操作')

    parser.add_argument('--writercsv', '-wcsv', action='store_true',
                        help='让写入器生成 CSV 流')

    parser.add_argument('--csvcross', action='store_true',
                        help='将交叉信号输出到 CSV')

    group = parser.add_mutually_exclusive_group()
    group.add_argument('--tframe', default='years', required=False,
                       choices=['days', 'weeks', 'months', 'years'],
                       help='收益/夏普比率计算的时间周期')

    group.add_argument('--legacyannual', action='store_true',
                       help='使用传统年度收益分析器')

    parser.add_argument('--cash', default=100000, type=int,
                        help='初始资金')

    parser.add_argument('--comm', default=2, type=float,
                        help='每笔操作的佣金')

    parser.add_argument('--mult', default=10, type=int,
                        help='期货乘数')

    parser.add_argument('--margin', default=2000.0, type=float,
                        help='每手期货的保证金')

    parser.add_argument('--stake', default=1, type=int,
                        help='每笔操作的交易数量')

    parser.add_argument('--plot', '-p', action='store_true',
                        help='绘制数据图表')

    parser.add_argument('--numfigs', '-n', default=1,
                        help='使用的图表数量')

    return parser.parse_args()


if __name__ == '__main__':
    runstrategy()
