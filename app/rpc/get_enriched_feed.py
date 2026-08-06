"""Thin gRPC handler for GetEnrichedFeed.

Single call returns trades already enriched with event titles — consumers
never make per-trade title requests.
"""

import grpc

import services.get_enriched_feed as svc
from generated import market_data_pb2


async def handle(request, context) -> market_data_pb2.GetEnrichedFeedResponse:
    try:
        trades = await svc.get_enriched_feed(limit=request.limit or 100, min_usdc=request.min_usdc)
        return market_data_pb2.GetEnrichedFeedResponse(
            trades=[market_data_pb2.EnrichedTrade(**svc.to_trade_proto(t)) for t in trades],
            count=len(trades),
        )
    except Exception as exc:
        context.set_code(grpc.StatusCode.INTERNAL)
        context.set_details(str(exc))
        return market_data_pb2.GetEnrichedFeedResponse()
