from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from alibabacloud_dypnsapi20170525.client import Client
from alibabacloud_dypnsapi20170525 import models as dypns_models
from alibabacloud_tea_openapi import models as open_api_models

if TYPE_CHECKING:
    from .main import AppConfig


class SmsProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class SmsSendResult:
    request_id: str | None
    biz_id: str | None


def sms_is_configured(config: AppConfig) -> bool:
    if getattr(config, "sms_provider_mode", "auto") in {"development", "disabled"}:
        return False
    return bool(
        config.aliyun_access_key_id
        and config.aliyun_access_key_secret
        and config.aliyun_sms_sign_name
        and config.aliyun_sms_template_code
    )


def _client(config: AppConfig) -> Client:
    client_config = open_api_models.Config(
        access_key_id=config.aliyun_access_key_id,
        access_key_secret=config.aliyun_access_key_secret,
        connect_timeout=3000,
        read_timeout=5000,
    )
    client_config.endpoint = config.aliyun_sms_endpoint
    return Client(client_config)


def send_sms_verify_code(config: AppConfig, phone: str) -> SmsSendResult:
    request = dypns_models.SendSmsVerifyCodeRequest(
        phone_number=phone,
        sign_name=config.aliyun_sms_sign_name,
        template_code=config.aliyun_sms_template_code,
        template_param='{"code":"##code##","min":"5"}',
        country_code=config.aliyun_sms_country_code,
        code_type=1,
        code_length=6,
        valid_time=300,
        interval=config.aliyun_sms_rate_seconds,
    )
    try:
        response = _client(config).send_sms_verify_code(request)
    except Exception as exc:
        raise SmsProviderError("阿里云短信发送请求失败。") from exc
    body = response.body
    if body is None or body.success is not True or body.code != "OK":
        message = body.message if body and body.message else "阿里云短信发送失败。"
        raise SmsProviderError(message)
    model = body.model
    return SmsSendResult(
        request_id=body.request_id,
        biz_id=model.biz_id if model else None,
    )


def check_sms_verify_code(
    config: AppConfig,
    phone: str,
    verify_code: str,
) -> tuple[bool, str | None]:
    request = dypns_models.CheckSmsVerifyCodeRequest(
        phone_number=phone,
        verify_code=verify_code,
        country_code=config.aliyun_sms_country_code,
    )
    try:
        response = _client(config).check_sms_verify_code(request)
    except Exception as exc:
        raise SmsProviderError("阿里云短信核验请求失败。") from exc
    body = response.body
    if body is None or body.success is not True or body.code != "OK":
        return False, body.request_id if body else None
    result = body.model.verify_result if body.model else None
    return str(result).upper() == "PASS", body.request_id
