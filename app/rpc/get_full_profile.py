"""Thin gRPC handler for GetFullProfile (absorbed from pm-wallet-info)."""

import grpc

import services.get_full_profile as svc
from generated import wallet_pb2


async def handle(request, context) -> wallet_pb2.FullProfile:
    try:
        info = await svc.get_full_profile(request.wallet)
        return wallet_pb2.FullProfile(**svc.to_full_profile_proto(info))
    except Exception as exc:
        context.set_code(grpc.StatusCode.INTERNAL)
        context.set_details(str(exc))
        return wallet_pb2.FullProfile()
