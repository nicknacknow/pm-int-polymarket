"""Thin gRPC handler for GetEvents.

Parses the request, delegates to the service, maps errors to gRPC status.
"""

import grpc

import services.get_events as svc
from generated import market_data_pb2


async def handle(request, context) -> market_data_pb2.GetEventsResponse:
    try:
        events = await svc.get_events(
            limit=request.limit or 20, offset=request.offset or 0, closed=bool(request.closed)
        )
        return market_data_pb2.GetEventsResponse(
            events=[market_data_pb2.Event(**svc.to_event_proto(e)) for e in events]
        )
    except Exception as exc:
        context.set_code(grpc.StatusCode.INTERNAL)
        context.set_details(str(exc))
        return market_data_pb2.GetEventsResponse()
