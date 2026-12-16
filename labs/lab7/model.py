from __future__ import annotations

from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class HeroEntity(Base):
    __tablename__ = "heroes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    class_code: Mapped[str]
    hero_level: Mapped[int]
    experience: Mapped[int]
    gold: Mapped[int]
    health: Mapped[int]
    items: Mapped[list[HeroItemEntity]] = relationship(
        back_populates="hero", cascade="all, delete-orphan", order_by="HeroItemEntity.id"
    )
    achievements: Mapped[list[AchievementEntity]] = relationship(
        cascade="all, delete-orphan", order_by="AchievementEntity.position"
    )


class HeroItemEntity(Base):
    __tablename__ = "hero_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"), index=True)
    hero: Mapped[HeroEntity] = relationship(back_populates="items")
    item_code: Mapped[str]
    slot: Mapped[str]
    enchantments: Mapped[list[EnchantmentEntity]] = relationship(
        cascade="all, delete-orphan", order_by="EnchantmentEntity.enchantment_index"
    )


class AchievementEntity(Base):
    __tablename__ = "hero_achievements"

    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str]


class EnchantmentEntity(Base):
    __tablename__ = "item_enchantments"

    item_id: Mapped[int] = mapped_column(ForeignKey("hero_items.id"), primary_key=True)
    enchantment_index: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str]
