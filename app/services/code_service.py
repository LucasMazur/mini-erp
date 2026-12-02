from __future__ import annotations


def generate_next_code(connection, entity: str, prefix: str, width: int = 6) -> str:
    """Gera um código sequencial dentro da transação do cadastro.

    A atualização atômica da sequência evita códigos duplicados quando
    mais de uma janela de cadastro é salva ao mesmo tempo.
    """
    if not entity or not prefix or width < 1:
        raise ValueError("Parâmetros inválidos para geração do código.")

    connection.execute(
        """
        INSERT INTO code_sequences (entity, prefix, last_value)
        VALUES (?, ?, 1)
        ON CONFLICT(entity) DO UPDATE SET
            last_value = code_sequences.last_value + 1
        """,
        (entity, prefix),
    )
    row = connection.execute(
        "SELECT prefix, last_value FROM code_sequences WHERE entity = ?",
        (entity,),
    ).fetchone()
    return f"{row['prefix']}-{row['last_value']:0{width}d}"
