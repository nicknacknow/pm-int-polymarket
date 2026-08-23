"""gRPC server — builds and serves both services, registers thin handlers."""

import asyncio
import logging

import grpc

from generated import market_data_pb2_grpc, wallet_pb2_grpc
from rpc import (
    get_enriched_feed,
    get_event_detail,
    get_events,
    get_full_profile,
    get_polymarket_profile,
    get_wallet_info,
    resolve_market_title,
)

logger = logging.getLogger(__name__)


class MarketDataServicer(market_data_pb2_grpc.MarketDataServiceServicer):
    async def GetEvents(self, request, context):
        return await get_events.handle(request, context)

    async def GetEventDetail(self, request, context):
        return await get_event_detail.handle(request, context)

    async def ResolveMarketTitle(self, request, context):
        return await resolve_market_title.handle(request, context)

    async def GetEnrichedFeed(self, request, context):
        return await get_enriched_feed.handle(request, context)


class WalletServicer(wallet_pb2_grpc.WalletServiceServicer):
    async def GetWalletInfo(self, request, context):
        return await get_wallet_info.handle(request, context)

    async def GetPolymarketProfile(self, request, context):
        return await get_polymarket_profile.handle(request, context)

    async def GetFullProfile(self, request, context):
        return await get_full_profile.handle(request, context)


async def serve(port: int = 50051) -> None:
    server = grpc.aio.server()
    market_data_pb2_grpc.add_MarketDataServiceServicer_to_server(MarketDataServicer(), server)
    wallet_pb2_grpc.add_WalletServiceServicer_to_server(WalletServicer(), server)
    server.add_insecure_port(f"[::]:{port}")
    logger.info("pm-int-polymarket listening on :%s", port)
    await server.start()
    await server.wait_for_termination()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(serve())


if __name__ == "__main__":
    main()
