"""Thin gRPC handler for GetWalletInfo (absorbed from pm-wallet-info)."""

import grpc

import services.get_wallet_info as svc
from generated import wallet_pb2


async def handle(request, context) -> wallet_pb2.WalletInfo:
    try:
        info = await svc.get_wallet_info(request.wallet)
        return wallet_pb2.WalletInfo(**svc.to_info_proto(info))
    except Exception as exc:
        context.set_code(grpc.StatusCode.INTERNAL)
        context.set_details(str(exc))
        return wallet_pb2.WalletInfo()
