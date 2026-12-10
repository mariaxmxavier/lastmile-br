"""Portuguese (pt_BR) text generation for synthetic delivery details and chats.

Profile layout used (from features.compute_profiles): ``duration_min_percentiles``
maps each category, plus the "OVERALL" key, to {"P25", "P50", "P75", "P95", "P99"}.
"""

import json
from datetime import timedelta

import numpy as np
import pandas as pd
from faker import Faker

ACCESS_TYPES = [
    "GATE",
    "DOORMAN",
    "BACK_HOUSE",
    "SIDE_ENTRANCE",
    "NO_BELL",
    "RECEPTION",
]
INSTRUCTIONS = {
    "GATE": ["Pode jogar por cima do portão.", "Deixar pelo portão {cor}."],
    "DOORMAN": ["Deixar na portaria.", "Entregar com o porteiro, bloco {bloco}."],
    "BACK_HOUSE": ["Casa dos fundos.", "Entrar pelo portão dos fundos."],
    "SIDE_ENTRANCE": ["Entrar pela lateral.", "Portão lateral {cor}."],
    "NO_BELL": [
        "Não tocar a campainha, {motivo}.",
        "Campainha quebrada, ligar ao chegar.",
    ],
    "RECEPTION": ["Deixar na recepção.", "Entregar na recepção do prédio."],
}
COLORS = ["azul", "verde", "preto", "branco", "vermelho"]
MOTIVOS = ["bebê dormindo", "cachorro bravo", "horário de descanso"]
PONTOS = [
    "padaria da esquina",
    "posto de gasolina",
    "farmácia",
    "praça principal",
    "escola municipal",
]
FAIL_REASONS = ["Cliente ausente", "Endereço não localizado"]
STORE_CANCEL = "Pedido cancelado pela loja"

# Dialogues: list of (role, template); placeholders {instr}, {comp}, {dur}, {falha}.
DIALOGUES = {
    "SUCCESS": [
        [
            ("DRIVER", "Oi, estou chegando no endereço."),
            ("CUSTOMER", "Obrigado! {instr}"),
            ("DRIVER", "Pedido deixado conforme combinado. Entrega concluída."),
        ],
        [
            ("DRIVER", "Cheguei no local, tudo certo por aqui."),
            ("CUSTOMER", "Ótimo, obrigado."),
            ("DRIVER", "Entrega finalizada."),
        ],
        [
            ("DRIVER", "Estou na porta. {instr}"),
            ("CUSTOMER", "Pode deixar, valeu!"),
            ("DRIVER", "Pedido entregue, obrigado."),
            ("CUSTOMER", "Obrigado!"),
        ],
    ],
    "AMBIGUOUS": [
        [
            ("DRIVER", "Estou no endereço, mas não encontro a entrada."),
            ("CUSTOMER", "Entre pelo {comp}."),
            ("DRIVER", "Achei, obrigado. Entrega concluída."),
        ],
        [
            ("DRIVER", "O GPS me deixou longe da entrada, onde fica exatamente?"),
            ("CUSTOMER", "{instr}"),
            ("DRIVER", "Certo, deixei o pedido no local indicado. Entrega finalizada."),
        ],
    ],
    "ANOMALOUS": [
        [
            ("DRIVER", "Desculpe a demora, houve trânsito intenso."),
            ("CUSTOMER", "Tudo bem, obrigado por avisar."),
            ("DRIVER", "Pedido entregue com atraso."),
        ],
        [
            ("DRIVER", "Estou chegando, peço desculpas pelo atraso de {dur} minutos."),
            ("CUSTOMER", "Sem problemas. {instr}"),
            ("DRIVER", "Entrega concluída."),
        ],
    ],
    "FAILED_CANCELLED": [
        [
            ("DRIVER", "Olá, o pedido foi cancelado pela loja."),
            ("CUSTOMER", "Ok, obrigado pelo aviso."),
            ("DRIVER", "Não será possível entregar. Motivo: {falha}."),
        ],
        [
            ("DRIVER", "Cheguei ao endereço, mas o pedido consta como cancelado."),
            ("CUSTOMER", "Não pedi nada agora, obrigado."),
        ],
    ],
    "FAILED_OPEN": [
        [
            ("DRIVER", "Cheguei ao endereço e ninguém atendeu."),
            ("CUSTOMER", "Estou chegando, aguarde um pouco."),
            ("DRIVER", "Sem resposta. Entrega não realizada. Motivo: {falha}."),
        ],
        [
            ("DRIVER", "Estou no local, ainda sem confirmação de entrega."),
            ("CUSTOMER", "Ainda estou a caminho, desculpe."),
            ("DRIVER", "Entrega em aberto, vou reportar ao suporte."),
        ],
    ],
}


def _pct_series(df, profiles, key, pct):
    """Maps each row's category to a profile percentile, falling back to OVERALL.

    Args:
        df: Frame with a category column.
        profiles: Profiles dict from features.compute_profiles.
        key: Profile section, e.g. ``duration_min_percentiles``.
        pct: Percentile key, e.g. ``P95``.

    Returns:
        Float array aligned with df rows.
    """
    block = profiles[key]
    by_cat = {c: v[pct] for c, v in block.items() if c != "OVERALL"}
    return (
        df["category"].map(by_cat).fillna(block["OVERALL"][pct]).to_numpy(dtype=float)
    )


def make_details(df, profiles, rng, progress=None):
    """Generates delivery details (address, access, instructions, issues) in pt_BR.

    Args:
        df: Frame with delivery_id, category, scenario, delivery_status, order_status,
            hub_city, hub_state, duration_min, gps_offset_m, dest_lat, dest_lon.
        profiles: Profile dict; uses profiles["duration_min_percentiles"] P95 per category.
        rng: numpy Generator used for all random choices.
        progress: Optional callable receiving the number of rows done.

    Returns:
        DataFrame with delivery_id, address, complement, reference, latitude,
        longitude, delivery_instructions, historical_issues, failure_reason,
        access_type, is_simulated.
    """
    n = len(df)
    fake = Faker("pt_BR")
    fake.seed_instance(int(rng.integers(2**31 - 1)))
    streets = np.array([fake.street_name() for _ in range(5000)], dtype=object)
    bairros = np.array([fake.bairro() for _ in range(5000)], dtype=object)

    street = streets[rng.integers(0, len(streets), n)]
    bairro = bairros[rng.integers(0, len(bairros), n)]
    number = rng.integers(1, 2000, n)
    access = rng.choice(ACCESS_TYPES, n)
    cor = rng.choice(COLORS, n)
    motivo = rng.choice(MOTIVOS, n)
    bloco = rng.choice(list("ABCDEFGH"), n)
    ponto = rng.choice(PONTOS, n)
    unit = rng.integers(1, 300, n)
    is_house = rng.integers(0, 2, n)

    complement = [
        f"Casa {u}, fundos" if h == 0 else f"Apto {u} Bloco {b}"
        for u, h, b in zip(unit, is_house, bloco)
    ]

    instr = np.empty(n, dtype=object)
    for t in ACCESS_TYPES:
        m = access == t
        pool = INSTRUCTIONS[t]
        idx = rng.integers(0, len(pool), int(m.sum()))
        instr[m] = [
            pool[i].format(cor=c, motivo=mo, bloco=b)
            for i, c, mo, b in zip(idx, cor[m], motivo[m], bloco[m])
        ]

    scenario = df["scenario"].to_numpy()
    cancel_store = df["order_status"].eq("CANCELED").to_numpy()
    failure = np.where(
        scenario == "FAILED",
        np.where(cancel_store, STORE_CANCEL, rng.choice(FAIL_REASONS, n)),
        None,
    ).astype(object)

    dur = df["duration_min"].to_numpy(dtype=float)
    p95 = _pct_series(df, profiles, "duration_min_percentiles", "P95")
    gps_off = df["gps_offset_m"].to_numpy(dtype=float)
    anomaly_text = np.array(
        [
            f"Entregas anteriores demoraram acima do normal ({d:.0f} min vs P95 {p:.0f} min)."
            for d, p in zip(dur, p95)
        ],
        dtype=object,
    )
    ambiguous_text = np.array(
        [
            f"Entregador já parou a {g:.0f} m do endereço; entrada confundida."
            for g in gps_off
        ],
        dtype=object,
    )
    issues = np.select(
        [scenario == "ANOMALOUS", scenario == "AMBIGUOUS", scenario == "FAILED"],
        [anomaly_text, ambiguous_text, failure],
        default="Sem ocorrências.",
    )

    if progress:
        progress(n)
    return pd.DataFrame(
        {
            "delivery_id": df["delivery_id"].to_numpy(),
            "address": [
                f"{s}, {k} - {br}, {city} - {uf}"
                for s, k, br, city, uf in zip(
                    street, number, bairro, df["hub_city"], df["hub_state"]
                )
            ],
            "complement": complement,
            "reference": [f"Próximo a {p}" for p in ponto],
            "latitude": df["dest_lat"].round(6).to_numpy(),
            "longitude": df["dest_lon"].round(6).to_numpy(),
            "delivery_instructions": instr,
            "historical_issues": issues,
            "failure_reason": failure,
            "access_type": access,
            "is_simulated": True,
        }
    )


def make_chats(df, details, rng, progress=None, chunk=50000):
    """Generates one nested chat per delivery, consistent with the outcome.

    Args:
        df: Frame with delivery_id, start_ts, duration_min, scenario, delivery_status.
        details: Output of make_details for the same delivery_ids.
        rng: numpy Generator used for dialogue selection.
        progress: Optional callable receiving the number of rows done.
        chunk: Rows per progress report.

    Returns:
        DataFrame with one row per delivery: conversation_id (int), delivery_id,
        n_messages, messages (JSON string of a list of dicts with message_id,
        timestamp ISO, sender_role, message_text; message_id runs 1..n within the
        conversation), is_simulated.
    """
    n = len(df)
    det = details.set_index("delivery_id").reindex(df["delivery_id"].to_numpy())
    scenario = df["scenario"].to_numpy()
    cancelled = df["delivery_status"].eq("CANCELLED").to_numpy()
    group = np.where(
        scenario == "FAILED",
        np.where(cancelled, "FAILED_CANCELLED", "FAILED_OPEN"),
        scenario,
    )
    choice = np.zeros(n, dtype=int)
    for g, pool in DIALOGUES.items():
        m = group == g
        choice[m] = rng.integers(0, len(pool), int(m.sum()))

    starts = df["start_ts"].to_numpy().astype("datetime64[ns]").astype(np.int64)
    durs = np.nan_to_num(df["duration_min"].to_numpy(dtype=float))
    ids = df["delivery_id"].to_numpy()
    instr = det["delivery_instructions"].to_numpy()
    comp = det["complement"].to_numpy()
    falha = det["failure_reason"].fillna("").to_numpy()

    counts = np.zeros(n, dtype=int)
    flat_ns, flat_roles, flat_texts = [], [], []
    for i in range(n):
        dialogue = DIALOGUES[group[i]][choice[i]]
        values = {
            "instr": instr[i],
            "comp": comp[i],
            "dur": f"{durs[i]:.0f}",
            "falha": falha[i],
        }
        total = len(dialogue)
        counts[i] = total
        for k, (role, tpl) in enumerate(dialogue):
            frac = 0.4 + 0.5 * (k + 1) / (total + 1)  # stays inside the trajectory
            flat_ns.append(starts[i] + int(durs[i] * frac * 60e9))
            flat_roles.append(role)
            flat_texts.append(tpl.format(**values))
        if progress and (i + 1) % chunk == 0:
            progress(i + 1)

    iso = (
        pd.to_datetime(np.asarray(flat_ns, dtype=np.int64), unit="ns")
        .strftime("%Y-%m-%dT%H:%M:%S")
        .tolist()
    )
    messages = []
    pos = 0
    for c in counts.tolist():
        messages.append(
            json.dumps(
                [
                    {
                        "message_id": k + 1,
                        "timestamp": iso[pos + k],
                        "sender_role": flat_roles[pos + k],
                        "message_text": flat_texts[pos + k],
                    }
                    for k in range(c)
                ],
                ensure_ascii=False,
            )
        )
        pos += c

    if progress:
        progress(n)
    return pd.DataFrame(
        {
            "conversation_id": np.arange(1, n + 1),
            "delivery_id": ids,
            "n_messages": counts,
            "messages": messages,
            "is_simulated": True,
        }
    )
