"""Thin gRPC handler for GetPolymarketProfile (absorbed from pm-wallet-info)."""

import grpc

import services.get_polymarket_profile as svc
from generated import wallet_pb2


async def handle(request, context) -> wallet_pb2.PolymarketProfile:
    try:
        profile = await svc.get_profile(request.wallet)
        return wallet_pb2.PolymarketProfile(**svc.to_profile_proto(profile))
    except Exception as exc:
        context.set_code(grpc.StatusCode.INTERNAL)
        context.set_details(str(exc))
        return wallet_pb2.PolymarketProfile()
