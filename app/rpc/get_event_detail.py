"""Thin gRPC handler for GetEventDetail.

Delegates to the service, which returns a normalized Event (handles
Gamma's camelCase field drift + nested markets).
"""

import grpc

import services.get_event_detail as svc
from generated import market_data_pb2


async def handle(request, context) -> market_data_pb2.Event:
    try:
        event = await svc.get_event_detail(request.event_id)
        if event is None:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details("event not found")
            return market_data_pb2.Event()
        return market_data_pb2.Event(**svc.to_event_proto(event))
    except Exception as exc:
        context.set_code(grpc.StatusCode.INTERNAL)
        context.set_details(str(exc))
        return market_data_pb2.Event()
