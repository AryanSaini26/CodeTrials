"""Fixture SQL participant primitives using an explicit local connection."""

from __future__ import annotations

import sqlite3


class FixtureSqlParticipant:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS transaction_inbox "
            "(fingerprint TEXT PRIMARY KEY, result_hash TEXT NOT NULL)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS transaction_outbox "
            "(message_id TEXT PRIMARY KEY, payload_hash TEXT NOT NULL, delivered INTEGER NOT NULL)"
        )

    def compare_and_set(
        self, table: str, key: str, expected_version: int, new_value: str
    ) -> bool:
        cursor = self.connection.execute(
            f"UPDATE {table} SET value = ?, version = version + 1 "
            "WHERE id = ? AND version = ?",
            (new_value, key, expected_version),
        )
        self.connection.commit()
        return cursor.rowcount == 1

    def record_effect_and_outbox(
        self, fingerprint: str, result_hash: str, message_id: str, payload_hash: str
    ) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO transaction_inbox(fingerprint, result_hash) VALUES (?, ?)",
                (fingerprint, result_hash),
            )
            self.connection.execute(
                "INSERT INTO transaction_outbox(message_id, payload_hash, delivered) "
                "VALUES (?, ?, 0)",
                (message_id, payload_hash),
            )

    def reconcile(self, fingerprint: str) -> str | None:
        row = self.connection.execute(
            "SELECT result_hash FROM transaction_inbox WHERE fingerprint = ?",
            (fingerprint,),
        ).fetchone()
        return None if row is None else str(row[0])

