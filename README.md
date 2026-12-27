<p align="center"><img src="custom_components/yuhang_water/brand/icon.png" width="88" alt="Yuhang Water integration icon"></p>

# 余杭水务 · Yuhang Water

把余杭水务公众号中的**水费账单、账户余额、欠费和抄表读数**接入 Home Assistant。

[![Tests](https://github.com/JuneLeGency/ha-yuhang-water/actions/workflows/validate.yml/badge.svg)](https://github.com/JuneLeGency/ha-yuhang-water/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/JuneLeGency/ha-yuhang-water)](https://github.com/JuneLeGency/ha-yuhang-water/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![HACS: Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://www.hacs.xyz/docs/faq/custom_repositories/)

这是社区维护的非官方只读集成，与供水公司、微信及支付宝无隶属或合作关系。图标为本项目原创标识，不是供水公司的商标。

## 适用范围

| 项目 | 支持情况 |
| --- | --- |
| 缴费单位 | 杭州余杭水务控股集团有限公司 |
| 数据入口 | `weixinbeginning.hzyhwater.com` 网上营业厅，`companyid=yuhang` |
| 授权方式 | 公众号绑定户号后，粘贴营业厅授权链接 |
| Home Assistant | 最低 2026.9.0；已在 Core 2026.9.1 / HAOS / Raspberry Pi 4 验证 |
| 更新方式 | 云端轮询，默认每 12 小时；支持手动刷新 |
| 多水表 | 支持从已绑定户号中选择，每个配置条目对应一块水表 |

只确认支持上述入口。杭州其他水务公司、迁移后的临平水务平台和支付宝生活缴费登录不在当前支持范围内。请以公众号实际域名及缴费单位为准，不要仅凭地名判断兼容性。

## 能看到什么

每块水表创建 **1 个设备、12 个实体**：

| 实体 | 类型 | 说明 |
| --- | --- | --- |
| 预存余额 | 金额传感器 | 上游账户余额，CNY |
| 当前欠费 | 金额传感器 | 当前应缴欠费；成功返回空欠费列表时为 0 |
| 欠费笔数 | 数量传感器 | 欠费记录数量 |
| 本年阶梯用水量 | 用量传感器 | 三个阶梯已用水量之和，m³ |
| 累计表读数 | 水量传感器 | 最近账单的本期行至，m³；支持长期统计 |
| 最近一期用水量 | 用量传感器 | 最近一个账期的水量，m³ |
| 最近一期账单金额 | 金额传感器 | 最近账单合计金额，CNY |
| 最近账单月份 | 文本传感器 | 上游账单标注月份 |
| 最近抄表日期 | 日期传感器 | 最近账单的本期抄表日期 |
| 最近查询成功时间 | 诊断传感器 | HA 最后成功查询接口的时间 |
| 最近一期已缴清 | 二元传感器 | 开启表示已缴清；不认识的状态保留未知 |
| 刷新水费数据 | 诊断按钮 | 重新查询只读数据 |

设备名称只展示户号末四位。实体 ID 由 Home Assistant 生成，编写自动化时请从实际实体页面复制。

## 安装

### HACS 自定义仓库

本仓库按 HACS 自定义集成结构发布，**尚未收录到 HACS 默认目录**。

1. 打开 HACS → 右上角菜单 → **自定义存储库**。
2. 仓库填写 `https://github.com/JuneLeGency/ha-yuhang-water`，类别选择 **Integration / 集成**。
3. 搜索 **余杭水务**，下载指定版本。
4. 重启 Home Assistant Core。

[在 HACS 中打开本仓库](https://my.home-assistant.io/redirect/hacs_repository/?owner=JuneLeGency&repository=ha-yuhang-water&category=integration)

### 手动安装

1. 从 [Releases](https://github.com/JuneLeGency/ha-yuhang-water/releases) 下载版本源码包。
2. 将其中的 `custom_components/yuhang_water` 文件夹复制到 HA 配置目录下：

   ```text
   /config/custom_components/yuhang_water/
   ├── __init__.py
   ├── manifest.json
   ├── config_flow.py
   ├── sensor.py
   └── ...
   ```

3. 保留文件夹内的全部文件，确认没有多套一层同名目录，然后重启 Core。

## 首次配置

1. 在水务官方公众号中完成户号绑定，确认能打开水费账单。
2. 重新进入公众号的**网上营业厅首页**，通过微信右上角菜单复制页面链接。
3. 链接应指向 `https://weixinbeginning.hzyhwater.com/app/…`，并含有 `companyid=yuhang` 和 `token` 参数。
4. 在 HA 中进入 **设置 → 设备与服务 → 添加集成 → 余杭水务**。
5. 把完整链接粘贴到**营业厅授权链接**栏并提交。
6. 只有一个户号时自动选择；多个户号时从列表选择。首次读取成功后才创建条目。

授权链接相当于登录凭据，**只填入自己的 HA，不要发到 Issue、群聊、截图或公开仓库**。不需要提供微信或支付宝密码。

如果复制出的链接已经变成 `/app/waterBill` 且没有 `token`，请从公众号菜单重新进入首页后再复制。通过浏览器打开查询页面会让授权 URL 留在该浏览器的历史记录中，请使用自己的设备。

## 数据口径：账期不等于自然月

例如，一张标记为“2030-03”的账单可能记录 1 月至 3 月的用水。它属于**最近一期用水量**，不能直接理解成“3 月用水量”。账单用量、金额和累计表读数实体附带：

- `bill_period`：账单月份。
- `previous_reading_date`：上期抄表日期。
- `reading_date`：本期抄表日期。

集成可通过本机协调器的 `data["bill_history"]` 读取本次查询返回的历史账单。「最近账单月份」的 `bill_history_count` 属性仅显示本次查询的有效账期数。记录按账期升序排列，字段沿用最近一期的金额、用量、缴清状态、账期和抄表信息。相同记录去重，同一账期有冲突时跳过。不增加请求，不将历史数组写入实体属性，不推算付款日或每日用量。

累计表读数来自账单，**不是实时水表遥测**。查询成功时间也不等于抄表时间。上游空值和无法识别的数字保持 `unknown`，请求失败时实体变为不可用，不会伪造余额或用量。

### 能源面板

在 HA 能源面板的用水设置中选择**累计表读数**，它声明了 `water` 设备类型与 `total_increasing` 状态类型。首次建立长期统计需要 HA 完成统计周期。

账单可能数月才更新一次，HA 会在获取新读数时记录增量，无法自动还原真实每日用水。本集成不回填历史统计，也不把账单金额转换成实时单价。

“最近一期用水量”和“本年阶梯用水量”不作为能源面板累计输入，避免重复统计及年初回退。

## 更新、重新授权与卸载

- **刷新**：设备页面 → 诊断 → 刷新水费数据。日常每 12 小时自动更新，无需频繁手动点击。
- **授权过期**：HA 会提示重新认证。重新打开公众号营业厅，复制新的授权链接并提交。
- **提前更新授权**：在集成条目菜单中选择“重新配置”。新授权必须仍绑定原水表，实体身份保留。
- **升级**：先备份 HA；通过 HACS 更新或替换同名组件目录，然后重启 Core。配置条目和历史数据由 HA 管理。
- **卸载**：先在设备与服务中删除集成条目，再从 HACS 卸载或移除组件目录，最后重启 Core。不会操作公众号绑定。

目前没有发现或验证自动续期接口。首版采用手动更新链接的方式，不承诺令牌永久有效。

## 常见问题

**搜索不到集成？**

确认文件在 `/config/custom_components/yuhang_water/` 下，重启 Core 后刷新浏览器。检查 HA 日志中的 `yuhang_water` 相关错误。

**提示没有已绑定户号？**

在支持的官方公众号里检查绑定，并重新进入营业厅获取链接。仅在支付宝生活缴费中添加户号，不一定完成了该公众号的账户绑定。

**提示暂时无法读取，或实体不可用？**

检查 HA 能否访问上述域名，以及营业厅本身能否正常查账。可能是网络超时、维护或接口变化；HTTP 403 不会一律被当作授权过期。先稍后刷新，只有明确授权失效才需要更新链接。

**余额为 0、已缴清，是插件替我缴费了吗？**

没有。插件只读取上游账单状态，不包含支付、代扣、开户、解绑或资料变更功能。

**能看每天用水量或检测漏水吗？**

当前版本读取结算账单和表读数，不提供实时流量、每日明细或漏水检测。不能用账单更新间隔来判断家中是否正在用水。

## 隐私与安全

- 令牌和选中的户号保存在 HA 配置条目中，HA 备份也可能包含这些数据。
- 请求仅发送到固定官方域名，使用 TLS 证书验证，不跟随 API 重定向。
- 仅实现 4 个前端已有的只读查询端点；不记录令牌、原始响应、姓名或住址。
- 无第三方代理、遥测或分析服务；不从网页执行远程代码。
- 不对令牌进行额外加密，依赖 HA 配置目录和备份的访问保护。

反馈请使用 [Issue 模板](https://github.com/JuneLeGency/ha-yuhang-water/issues/new/choose)，只提交版本、现象和脱敏错误。请勿上传 HAR、完整诊断包、`.storage`、配置备份或带令牌的链接。安全问题见 [SECURITY.md](SECURITY.md)。

## 开发与验证

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
ruff check .
ruff format --check .
```

协议和解析测试只使用虚构数据，不需要真实账号，也不访问水务服务。覆盖空值、单位解析、跨月账期、欠费合计、授权失效、账户范围检查及重定向保护。

在装有对应 Home Assistant 版本的开发环境中，还可运行：

```bash
PYTHONPATH=. python tests/runtime_checks.py
```

配置流程检查全部模拟上游接口，验证新建、重复添加、重新认证、重新配置、户号不匹配和失效授权。

实机验证范围为单户号：平台加载、首次登录、12 个实体及账单数据核对。多户号、令牌长期有效期、跨年度变化及换表情形仍需要更多真实环境验证。协议依据见 [docs/protocol.md](docs/protocol.md)。

## 许可证

[MIT](LICENSE)。欢迎提交脱敏的兼容性反馈、修复和测试。本项目自行实现与公开前端相同的查询协议，不包含官方前端源码或用户账户数据。
