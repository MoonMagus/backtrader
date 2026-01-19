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
工作日填充器

本模块提供 WeekDaysFiller 类，用于在交易日数据中填充缺失的工作日。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import datetime


class WeekDaysFiller(object):
    """K 线填充器，用于在交易日中添加缺失的日历日"""
    # 日期比较的初始值
    ONEDAY = datetime.timedelta(days=1)
    lastdt = datetime.date.max - ONEDAY

    def __init__(self, data, fillclose=False):
        self.fillclose = fillclose
        self.voidbar = [float('Nan')] * data.size()  # 初始化空 K 线

    def __call__(self, data):
        """
        为没有数据的工作日添加空 K 线（NaN）或使用上一个收盘价填充

        参数：
          - data: 要过滤/处理的数据源

        返回：
          - True（始终）：K 线被移除（即使放回堆栈）
        """
        dt = data.datetime.date()  # 当前日期（整数格式）
        lastdt = self.lastdt + self.ONEDAY  # 将上次看到的日期向前移动一天

        while lastdt < dt:  # 遍历缺口 K 线
            if lastdt.isoweekday() < 6:  # 周一至周五
                # 填充日期并将新 K 线添加到堆栈
                if self.fillclose:
                    self.voidbar = [self.lastclose] * data.size()
                dtime = datetime.datetime.combine(lastdt, data.p.sessionend)
                self.voidbar[-1] = data.date2num(dtime)
                data._add2stack(self.voidbar[:])

            lastdt += self.ONEDAY  # 将 lastdt 向前移动

        self.lastdt = dt  # 记录上次看到的日期

        self.lastclose = data.close[0]
        data._save2stack(erase=True)  # 将当前 K 线放入堆栈并从流中移除
        return True  # K 线在堆栈中（新的和原始的）
