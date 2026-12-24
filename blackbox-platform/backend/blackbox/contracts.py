"""Public input types for clients. Never filter a test before it reaches the service."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, create_model


class Empty(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Identifier(Empty):
    id: str


class Customer(Identifier):
    name: str
    tier: Literal["Standard", "Silver", "Gold"]


class Product(Identifier):
    name: str
    category: str
    price: int
    stock: int


class Basket(Empty):
    customer: str
    lines: dict[str, int]


class Payment(Identifier):
    amount: int


def payloads(extended: bool):
    actions = dict(
        customer=Customer,
        product=Product,
        quote=Basket,
        submit=Basket,
        snapshot=Empty,
        cancel=Identifier,
    )
    if extended:
        actions.update(
            approve=Identifier, reject=Identifier, invoice=Identifier, pay=Payment, report=Empty
        )
        role = Literal["sales", "manager", "finance"]
        return {
            op: create_model(op.title() + "Request", __base__=model, actor=(role, "sales"))
            for op, model in actions.items()
        }
    return actions
