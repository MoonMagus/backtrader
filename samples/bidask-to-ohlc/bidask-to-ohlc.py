#!/usr/bin/env python
# -*- coding: utf-8; py-indent-offset:4 -*-
###############################################################################
#
# Copyright (C) 2015-2023 Daniel Rodriguez
#
# 本程序为自由软件：您可以根据自由软件基金会发布的 GNU 通用公共许可证的条款
# 重新分发和/或修改它，许可证版本为第 3 版或（由您选择）任何更高版本。
#
# 分发本程序是希望它能有所用处，但不提供任何担保；甚至不提供适销性或特定
# 用途适用性的默示担保。详情请参阅 GNU 通用公共许可证。
#
# 您应该已经收到了随本程序附带的 GNU 通用公共许可证副本。
# 如果没有，请访问 <http://www.gnu.org/licenses/>。
#
###############################################################################
"""
买卖价差数据转 OHLC 示例

演示如何将 Tick 级别的买卖报价数据重采样为 OHLC（开高低收）K线数据
"""
from __future__ import (absolute_import, division, print_function, )

import argparse
import backtrader as bt
import backtrader.feeds as btfeeds


class St(bt.Strategy):
    """简单策略：打印每根K线的 OHLCV 数据"""

    def next(self):
        print(','.join(str(x) for x in [
            self.data.datetime.datetime(),
            self.data.open[0], self.data.high[0],
            self.data.high[0], self.data.close[0],
            self.data.volume[0]]))


def runstrat():
    args = parse_args()

    cerebro = bt.Cerebro()

    data = btfeeds.GenericCSVData(
        dataname=args.data,
        dtformat='%d/%m/%y',
        # tmformat='%H%M%S',  # 时间格式，已是默认值
        # datetime=0,  # 日期时间列位置，默认为第0列
        time=1,  # 时间列位置
        open=5,  # 开盘价列位置
        high=5,
        low=5,
        close=5,
        volume=7,
        openinterest=-1,  # -1 表示数据中不包含持仓量
        timeframe=bt.TimeFrame.Ticks)

    cerebro.resampledata(data,
                         timeframe=bt.TimeFrame.Ticks,
                         compression=args.compression)

    cerebro.addstrategy(St)

    cerebro.run()
    if args.plot:
        cerebro.plot(style='bar')


def parse_args():
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description='买卖价差数据转 OHLC K线')

    parser.add_argument('--data', required=False,
                        default='../../datas/bidask2.csv',
                        help='输入数据文件路径')

    parser.add_argument('--compression', required=False, default=2, type=int,
                        help='K线压缩比例（多少个 Tick 合并为一根K线）')

    parser.add_argument('--plot', required=False, action='store_true',
                        help='是否绘制图表')

    return parser.parse_args()


if __name__ == '__main__':
    runstrat()
