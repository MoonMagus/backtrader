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
VWR（变异加权收益）分析器示例

本示例演示如何使用 VWR 分析器来评估策略的风险调整后收益，
同时展示了 SQN、夏普比率等其他分析器的使用方法。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import datetime

import backtrader as bt

TFRAMES = dict(
    days=bt.TimeFrame.Days,
    weeks=bt.TimeFrame.Weeks,
    months=bt.TimeFrame.Months,
    years=bt.TimeFrame.Years)


def runstrat(pargs=None):
    args = parse_args(pargs)

    # 创建 cerebro 引擎
    cerebro = bt.Cerebro()

    if args.cash is not None:
        cerebro.broker.set_cash(args.cash)

    dkwargs = dict()
    # 从参数获取日期
    if args.fromdate is not None:
        fromdate = datetime.datetime.strptime(args.fromdate, '%Y-%m-%d')
        dkwargs['fromdate'] = fromdate
    if args.todate is not None:
        todate = datetime.datetime.strptime(args.todate, '%Y-%m-%d')
        dkwargs['todate'] = todate

    # 创建数据源
    data = bt.feeds.BacktraderCSVData(dataname=args.data, **dkwargs)
    cerebro.adddata(data)  # 将数据添加到 cerebro

    cerebro.addstrategy(bt.strategies.SMA_CrossOver)  # 添加策略

    lrkwargs = dict()
    if args.tframe is not None:
        lrkwargs['timeframe'] = TFRAMES[args.tframe]

    if args.tann is not None:
        lrkwargs['tann'] = args.tann

    cerebro.addanalyzer(bt.analyzers.Returns, **lrkwargs)  # 收益分析器

    vwrkwargs = dict()
    if args.tframe is not None:
        vwrkwargs['timeframe'] = TFRAMES[args.tframe]

    if args.tann is not None:
        vwrkwargs['tann'] = args.tann

    if args.sigma_max is not None:
        vwrkwargs['sigma_max'] = args.sigma_max

    if args.tau is not None:
        vwrkwargs['tau'] = args.tau

    cerebro.addanalyzer(bt.analyzers.SQN)  # SQN 分析器
    cerebro.addanalyzer(bt.analyzers.SharpeRatio_A)  # 年化夏普比率分析器
    cerebro.addanalyzer(bt.analyzers.VWR, **vwrkwargs)  # VWR 分析器
    # 时间收益分析器示例
    cerebro.addanalyzer(bt.analyzers.TimeReturn,
                        timeframe=bt.TimeFrame.Months)
    cerebro.addanalyzer(bt.analyzers.TimeReturn,
                        timeframe=bt.TimeFrame.Years)

    # 添加写入器以获取输出
    cerebro.addwriter(bt.WriterFile, csv=args.writercsv, rounding=4)

    cerebro.run()  # 运行回测

    # 如果请求则绘图
    if args.plot:
        pkwargs = dict(style='bar')
        if args.plot is not True:  # evals to True but is not True
            npkwargs = eval('dict(' + args.plot + ')')  # args were passed
            pkwargs.update(npkwargs)

        cerebro.plot(**pkwargs)


def parse_args(pargs=None):
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description='VWR（变异加权收益）分析器示例')

    parser.add_argument('--data', '-d',
                        default='../../datas/2005-2006-day-001.txt',
                        help='添加到系统的数据文件')

    parser.add_argument('--cash', default=None, type=float, required=False,
                        help='初始资金')

    parser.add_argument('--fromdate', '-f',
                        default=None,
                        help='开始日期，格式：YYYY-MM-DD')

    parser.add_argument('--todate', '-t',
                        default=None,
                        help='结束日期，格式：YYYY-MM-DD')

    parser.add_argument('--writercsv', '-wcsv', action='store_true',
                        help='让写入器生成 CSV 流')

    parser.add_argument('--tframe', '--timeframe', default=None,
                        required=False, choices=TFRAMES.keys(),
                        help='收益/夏普比率计算的时间周期')

    parser.add_argument('--sigma-max', required=False, action='store',
                        type=float, default=None,
                        help='VWR 最大 Sigma 值')

    parser.add_argument('--tau', required=False, action='store',
                        type=float, default=None,
                        help='VWR tau 因子')

    parser.add_argument('--tann', required=False, action='store',
                        type=float, default=None,
                        help='年化因子')

    parser.add_argument('--stddev-sample', required=False, action='store_true',
                        help='标准差计算时使用贝塞尔校正')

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
