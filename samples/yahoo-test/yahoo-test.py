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
Yahoo 数据测试示例

本示例演示如何使用 Yahoo Finance 数据源进行回测。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import datetime

import backtrader as bt
import backtrader.indicators as btind
import backtrader.feeds as btfeeds
import backtrader.filters as btfilters


def runstrat():
    args = parse_args()

    # 创建 cerebro 引擎
    cerebro = bt.Cerebro(stdstats=False)

    # 添加策略
    cerebro.addstrategy(bt.Strategy)

    # 从参数获取日期
    fromdate = datetime.datetime.strptime(args.fromdate, '%Y-%m-%d')
    todate = datetime.datetime.strptime(args.todate, '%Y-%m-%d')

    data = btfeeds.YahooFinanceData(
        dataname=args.data,
        fromdate=fromdate,
        todate=todate)

    # 添加数据（而非原始数据的重采样版本）
    cerebro.adddata(data)

    # 如果需要，添加简单移动平均线
    cerebro.addindicator(btind.SMA, period=args.period)

    # 添加 CSV 写入器
    if args.writer:
        cerebro.addwriter(bt.WriterFile, csv=args.wrcsv)

    # 运行回测
    cerebro.run()

    # 如果请求则绘图
    if args.plot:
        cerebro.plot(style='bar', numfigs=args.numfigs, volume=False)


def parse_args():
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description='日历日过滤器示例')

    parser.add_argument('--data', '-d',
                        default='YHOO',
                        help='从 Yahoo 下载的股票代码')

    parser.add_argument('--fromdate', '-f',
                        default='2006-01-01',
                        help='开始日期，格式：YYYY-MM-DD')

    parser.add_argument('--todate', '-t',
                        default='2006-12-31',
                        help='结束日期，格式：YYYY-MM-DD')

    parser.add_argument('--period', default=15, type=int,
                        help='简单移动平均线的周期')

    parser.add_argument('--writer', '-w', action='store_true',
                        help='添加写入器到 cerebro')

    parser.add_argument('--wrcsv', '-wc', action='store_true',
                        help='在写入器中启用 CSV 输出')

    parser.add_argument('--plot', '-p', action='store_true',
                        help='绘制数据图表')

    parser.add_argument('--numfigs', '-n', default=1, type=int,
                        help='使用的图表数量')

    return parser.parse_args()


if __name__ == '__main__':
    runstrat()
