""" 朴朴签到
@crontab: 19 8,19 * * * cd ${BASE_PATH} && python pupu.py 2>&1 | tee -a logs/pupu.log
"""
import json
import os
import random
import time
from sys import exit
from datetime import datetime, timedelta
from urllib.parse import urlparse

import requests
from requests.packages.urllib3.exceptions import InsecureRequestWarning
from dotenv import dotenv_values
# 禁用安全请求警告
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

from pyutils.notify_util import Feishu, Pushme
from pyutils.date_util import now


send_msg, one_msg = '', ''
def Log(cont=''):
    global send_msg, one_msg
    print(f'[{now()}]'+cont)
    if cont:
        one_msg += f'{cont}\n'
        send_msg += f'{cont}\n'

def read_tokens(token_file_path):
    if os.path.exists(token_file_path):
        with open(token_file_path, 'r') as fr:
            tokens = [line.strip() for line in fr if line.strip()]
    else:
        tokens = [
            'A4c6EZ2KMuSHkBqPHTFH5JpkGjvRxNbX7CpVz5D4+9rQ1/+VRwPW7aTEim4veTkdI9j9mq6yHO0VIj6NSOU08A0josK8ywMsfQ4X4CwYv+k=#156****4780',
            'FYd2GIdUDYmzJUuiqPDEdJN+AEoKk7SSuIXSCIifdO9QddaBiNhFmfU4QdQnkihTfXUjN0akPXs361QDgObVcMU31aQ8ixN8BcqjyYeYASw=#132****2531',
        ]
    return tokens

def persist_tokens(new_tokens, token_file_path):
    with open(token_file_path, 'w') as fw:
        fw.write('\n'.join(new_tokens))

class PuPu:
    def __init__(self, info, index, access_token=None,user_id=None):
        split_info = info.split('@') if '@' in info else info.split('#')
        self.refresh_token = split_info[0]
        self.index = index + 1
        self.phone = 'unknown' if len(split_info)==1 else split_info[1]

        Log(f"\n---------开始执行第{self.index}个账号>>>>>")
        self.s = requests.session()
        self.s.verify = False
        self.UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x6309080f) XWEB/8555'
        self.headers = {
            'Authorization': '',
            'Accept': 'application/json, text/plain, */*',
            'User-Agent': self.UA,
            'Origin': 'https://ma.pupumall.com',
            'Sec-Fetch-Site': 'cross-site',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Dest': 'empty',
            'Referer': 'https://ma.pupumall.com/',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'pp-os': '0'
        }
        self.location = {}
        self.store_id = None
        self.zip = None
        self.lng = None
        self.lat = None
        self.params = {'supplement_id': '', 'lat_y': '', 'lng_x': '',}
        if access_token:
            self.access_token = access_token
            self.headers['Authorization'] = access_token
            self.headers['pp-userid'] = user_id
        self.near_location_by_city()
        self.wait_time = random.randint(1000, 3000) / 1000.0  # 转换为秒

    def make_request(self, url, method='post', headers={}, params='', data={}):
        parsed_url = urlparse(url)
        host = parsed_url.netloc
        self.headers['Host'] = host
        if headers == {}:
            headers = self.headers
        if data =={}:
            data = self.params
        try:
            if method.lower() == 'get':
                response = self.s.get(url, headers=headers, verify=False,params=params)
            elif method.lower() == 'post':
                response = self.s.post(url, headers=headers, json=data, verify=False)
            else:
                raise ValueError("不支持的请求方法: " + method)

            return response.json()
        except requests.exceptions.RequestException as e:
            print("请求异常：", e)
        except ValueError as e:
            print("值错误或不支持的请求方法：", e)
        except Exception as e:
            print("发生了未知错误：", e)

    def near_location_by_city(self):
        print('>>>>>>开始随机选择位置')
        url = 'https://j1.pupuapi.com/client/store/place/near_location_by_city/v2'
        # 生成随机的四位数
        random_digits = ''.join(random.choices('0123456789', k=12))
        # 准备查询参数
        search_params = {
            'lng': '113.461' + random_digits,
            'lat': '23.114' + random_digits
        }
        try:
            result =self.make_request(url, method='get', params=search_params)
            errcode = result.get('errcode', -1)
            if errcode == 0:
                data = result.get('data')
                # 假设randomList是一个选择列表中随机元素的方法
                self.location = random.choice(data)
                self.store_id = self.location['service_store_id']
                self.zip = self.location['city_zip']
                self.lng = str(self.location['lng_x'])
                self.lat = str(self.location['lat_y'])
                self.params['lat_y'] = self.lat
                self.params['lat_x'] = self.lng
                # 更新请求头部
                self.headers['pp_storeid'] = self.store_id
                self.headers['pp-cityzip'] = str(self.zip)
                print('>选取随机地点成功')
            else:
                errmsg = result.get('errmsg', '')
                print(f'>选取随机地点失败[{errcode}]: {errmsg}')
        except Exception as e:
            print(e)

    def get_AccessToken(self):
        # Log('获取access_token')
        url = "https://cauth.pupuapi.com/clientauth/user/refresh_token"
        data = {"refresh_token": self.refresh_token}
        headers = {
            "User-Agent": "Pupumall/4.7.3;Android/11;dda37894d1b4c3ed09b6272c55b37cf2",
            "Content-Type": "application/json; charset=UTF-8",
            "Host": "cauth.pupuapi.com",
            "Connection": "Keep-Alive",
            "Accept-Encoding": "gzip"
        }

        try:
            response = requests.put(url, headers=headers, data=json.dumps(data), verify=False)
            response.raise_for_status()

            json_response = response.json()
            print(json_response)
            data = json_response.get('data', {})
            access_token = data.get('access_token', '')
            if access_token:
                self.access_token = f'Bearer ' + access_token
                self.refresh_token = data.get('refresh_token', '')
                self.user_id = data.get('user_id')
                self.name = data.get('nick_name', '')
                self.is_new_user = data.get('is_new_user', '')
                self.headers['Authorization'] = self.access_token
                self.headers['pp-userid'] = self.user_id
                self.status = True
                # print(f'账号【{self.index}】access_token：{self.access_token}')
                return True
            else:
                return False
        except requests.exceptions.HTTPError as http_err:
            Log(f"HTTP请求出错: {http_err}")
        except requests.exceptions.ConnectionError as conn_err:
            Log(f"网络连接出错: {conn_err}")
        except requests.exceptions.Timeout as timeout_err:
            Log(f"请求超时: {timeout_err}")
        except requests.exceptions.RequestException as req_err:
            Log(f"出现了一个意外的请求错误: {req_err}")
        except json.JSONDecodeError as json_err:
            Log(f"JSON解码错误: {json_err}")
        return False

    def getUserInfo(self):
        Log(f'>>>>>>获取用户信息')
        url = "https://cauth.pupuapi.com/clientauth/user/info"

        # response = self.do_request(url, headers=headers,req_type='get')
        response = self.make_request(url, method='get')
        # print(response)
        if 'errcode' in response and response.get('errcode', '') == 0:
            data = response.get('data')
            self.user_id = data.get('user_id')
            phone_number = data['phone']
            self.phone = phone_number[:3] + '****' + phone_number[7:]
            self.invite_code = data['invite_code']
            Log(f'手机号：【{self.phone}】')
            print(f'用户ID：【{self.user_id}】\n邀请码：【{self.invite_code}】')
            # new_data = {
            #     self.user_id:
            #         {
            #             'phone': self.phone,
            #             'invite_code': self.invite_code
            #         }
            # }
            # CHERWIN_TOOLS.SAVE_INVITE_CODE("INVITE_CODE/PPCS_INVITE_CODE.json", new_data)
            return True
        else:
            Log(f'>获取用户信息失败')
            print(response)
            return False

    def signStu(self):
        Log(f'>>>>>>获取签到状态')
        url = 'https://j1.pupuapi.com/client/game/sign/v2/index'
        try:
            result = self.make_request(url, 'get')
            errcode = result.get('errcode', 1)
            if errcode == 0:
                data = result.get('data', {})
                is_signed = data.get('is_signed', 0)
                if is_signed:
                    Log('今天已签到')
                else:
                    self.sign()
            else:
                errmsg = result.get('errmsg', '')
                print('查询签到信息失败[{}]: {}'.format(errcode, errmsg))
        except Exception as e:
            print('签到索引过程中发生错误: {}'.format(e))

    def getCoinInfo(self):
        url = "https://j1.pupuapi.com/client/coin"
        # response = self.do_request(url, req_type='get')
        response = self.make_request(url,method='get')
        # print(response)
        if 'errcode' in response and response.get('errcode', '') == 0:
            data = response.get('data')
            # 当前朴分
            coin = data['balance']
            Log(f'当前朴分：【{coin}】')
        else:
            Log(f'>获取当前朴分失败')
            print(response)

    def sign(self):
        Log(f'>>>>>>开始签到')
        url = "https://j1.pupuapi.com/client/game/sign/v2?supplement_id="
        # 签到
        data = {'supplement_id': ''}
        try:
            result = self.make_request(url, 'post', data=data)
            errcode = result.get('errcode', 1)
            if errcode == 0:
                data = result.get('data', {})
                daily_sign_coin = data.get('daily_sign_coin', 0)
                coupon_list = data.get('coupon_list', [])

                rewards = [str(daily_sign_coin) + '积分']
                for coupon in coupon_list:
                    condition_amount = '{:.2f}'.format(coupon['condition_amount'] / 100)
                    discount_amount = '{:.2f}'.format(coupon['discount_amount'] / 100)
                    rewards.append('满{}减{}券'.format(condition_amount, discount_amount))
                    if float(condition_amount) <= 45.00:
                        try:
                            feishu.send_markdown(title='朴朴签到', markdown_content=f"[朴朴][{self.phone}]抽中优质券：{rewards[-1]}")
                            pushme.send_markdown(title='[#朴朴!朴]朴朴签到', markdown_content=f"[朴朴][{self.phone}]抽中优质券：{rewards[-1]}")
                        except Exception as e:
                            print(e)
                Log('签到成功: ' + ', '.join(rewards))
                if int(daily_sign_coin) >= 50:
                    feishu.send_markdown(title='朴朴签到', markdown_content=f"[朴朴][{self.phone}]签到优质积分：{daily_sign_coin}积分(≈{round(int(daily_sign_coin)/200,2)}元)")
                    pushme.send_markdown(title='[#朴朴!朴]朴朴签到', markdown_content=f"[朴朴][{self.phone}]签到优质积分：{daily_sign_coin}积分(≈{round(int(daily_sign_coin)/200,2)}元)")
            else:
                errmsg = result.get('errmsg', '')
                Log('签到失败[{}]: {}'.format(errcode, errmsg))
        except Exception as e:
            Log('签到过程中发生错误: {}'.format(e))

    def main(self):
        # print(self.refresh_token)
        if self.get_AccessToken():
            print('成功获取了access token.')
            time.sleep(1); self.getUserInfo()
            time.sleep(1); self.signStu()
            time.sleep(1); self.getCoinInfo()
            return True
        else:
            Log( f'账号[{self.index}] refresh_token:\n【{self.refresh_token}】\n已失效请及时更新')
            return False

if __name__ == '__main__':
    cfg = dotenv_values()
    feishu, pushme = Feishu(cfg['FEISHU_WEBHOOK_TOKEN']), Pushme(cfg['PUSHME_PUSH_KEY'])
    print('\n'*3 + '='*15 + now() + '='*15)

    token_file_path = 'data/pupu.cookie'
    tokens = read_tokens(token_file_path)
    new_tokens = tokens[:]
    for index, token_info in enumerate(tokens):
        onePP = PuPu(token_info, index)
        run_result = onePP.main()
        if run_result:
            new_tokens[index] = onePP.refresh_token + '#' + onePP.phone
        persist_tokens(new_tokens, token_file_path)
        time.sleep(1)

