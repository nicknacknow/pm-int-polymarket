"""Thin gRPC handler for ResolveMarketTitle.

Delegates to the 3-tier resolver in services. Returns NOT_FOUND when
the market cannot be resolved.
"""

import grpc

import services.resolve_market_title as svc
from generated import market_data_pb2


async def handle(request, context) -> market_data_pb2.ResolveMarketTitleResponse:
    try:
        title = await svc.resolve(request.condition_id, request.token_id)
        if not title:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details("market not resolvable")
            return market_data_pb2.ResolveMarketTitleResponse(title="")
        return market_data_pb2.ResolveMarketTitleResponse(title=title)
    except Exception as exc:
        context.set_code(grpc.StatusCode.INTERNAL)
        context.set_details(str(exc))
        return market_data_pb2.ResolveMarketTitleResponse(title="")
