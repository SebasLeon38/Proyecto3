from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError
from bson import ObjectId
from datetime import datetime, timezone
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URI = os.environ.get(
    "MONGO_URI",
    "mongodb://ISIS2304A14202620:pONvWK1ofmtU@157.253.236.88:8087/",
)
client = MongoClient(MONGO_URI)
db = client["ISIS2304A14202620"]


def serializar_doc(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    return doc


def parsear_fecha(fecha_str: str) -> datetime:
    return datetime.strptime(fecha_str[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)


def validar_oid(id_str: str) -> ObjectId:
    try:
        return ObjectId(id_str)
    except Exception:
        raise HTTPException(status_code=400, detail="ID de documento inválido")

@app.get("/")
def inicio():
    return {
        "estado": "API funcionando correctamente",
        "base_datos": "ISIS2304A14202620",
    }

@app.post("/resenas")
def post_resena(datos: dict):
    doc = {
        "id_viaje": int(datos["id_viaje"]),
        "id_reserva": int(datos["id_reserva"]),
        "pasajero": {
            "documento_identidad": str(datos["pasajero_id"]),
            "nombre": str(datos["pasajero_nombre"]),
        },
        "conductor": {
            "documento_identidad": str(datos["conductor_id"]),
            "nombre": str(datos["conductor_nombre"]),
            "universidad": str(datos.get("conductor_universidad", "Uniandes")),
            "zona_tarifaria_origen": str(datos.get("zona_tarifaria_origen", "Norte")),
        },
        "calificacion": int(datos["calificacion"]),
        "comentario": str(datos["comentario"]).strip(),
        "estado": "publicada",
        "utilidad": 0,
        "fecha_creacion": datetime.now(timezone.utc),
    }
    try:
        resultado = db["resenas"].insert_one(doc)
        doc["_id"] = str(resultado.inserted_id)
        return {"mensaje": "Reseña guardada", "resena": doc}
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Ya existe una reseña para este viaje y pasajero.",
        )
    except PyMongoError as e:
        raise HTTPException(status_code=400, detail=f"Error en MongoDB: {str(e)}")


@app.put("/resenas/{resena_id}")
def put_resena(resena_id: str, datos: dict):
    oid = validar_oid(resena_id)
    actual = db["resenas"].find_one({"_id": oid})
    if not actual:
        raise HTTPException(status_code=404, detail="Reseña no encontrada")
    if actual.get("estado") == "eliminada":
        raise HTTPException(
            status_code=403,
            detail="No se puede editar una reseña eliminada por el conductor.",
        )
    try:
        db["resenas"].update_one(
            {"_id": oid},
            {
                "$set": {
                    "calificacion": int(datos["calificacion"]),
                    "comentario": str(datos["comentario"]).strip(),
                    "fecha_edicion": datetime.now(timezone.utc),
                }
            },
        )
        return {"mensaje": "Reseña actualizada"}
    except PyMongoError as e:
        raise HTTPException(status_code=400, detail=f"Error en MongoDB: {str(e)}")


@app.delete("/resenas/{resena_id}")
def delete_resena_pasajero(resena_id: str):
    oid = validar_oid(resena_id)
    res = db["resenas"].update_one(
        {"_id": oid},
        {
            "$set": {
                "estado": "eliminada",
                "fecha_eliminacion": datetime.now(timezone.utc),
            }
        },
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Reseña no encontrada")
    return {"mensaje": "Reseña eliminada"}

@app.get("/conductores/{conductor_id}/resenas")
def get_resenas_conductor(
    conductor_id: str,
    orden: str = Query("fecha"),
    page: int = Query(1, ge=1),
    size: int = Query(5, ge=1, le=50),
):
    filtro = {
        "conductor.documento_identidad": str(conductor_id),
        "estado": {"$in": ["publicada", "destacada"]},
    }
    campo_orden = "utilidad" if orden == "utilidad" else "fecha_creacion"
    total = db["resenas"].count_documents(filtro)
    skip = (page - 1) * size

    cursor = (
        db["resenas"]
        .find(filtro)
        .sort([(campo_orden, -1), ("fecha_creacion", -1)])
        .skip(skip)
        .limit(size)
    )
    resenas = [serializar_doc(r) for r in cursor]

    todas = list(db["resenas"].find(filtro, {"calificacion": 1}))
    promedio = (
        round(sum(x["calificacion"] for x in todas) / len(todas), 2)
        if todas
        else None
    )

    return {
        "conductor_id": conductor_id,
        "promedio": promedio,
        "total": total,
        "page": page,
        "size": size,
        "total_pages": max(1, (total + size - 1) // size),
        "resenas": resenas,
    }


@app.post("/resenas/{resena_id}/util")
def post_voto_util(resena_id: str):
    oid = validar_oid(resena_id)
    res = db["resenas"].update_one({"_id": oid}, {"$inc": {"utilidad": 1}})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Reseña no encontrada")
    return {"mensaje": "Voto útil registrado"}


@app.get("/pasajeros/{pasajero_id}/resenas")
def get_historial_pasajero(pasajero_id: str):
    cursor = (
        db["resenas"]
        .find({"pasajero.documento_identidad": str(pasajero_id)})
        .sort("fecha_creacion", -1)
    )
    lista = []
    for r in cursor:
        doc = serializar_doc(r)
        doc["tiene_respuesta"] = isinstance(doc.get("respuesta"), dict)
        lista.append(doc)
    return {"pasajero_id": pasajero_id, "total": len(lista), "resenas": lista}


@app.post("/calificaciones-pasajeros")
def post_calificacion_pasajero(datos: dict):
    comentario = datos.get("comentario")
    doc = {
        "id_viaje": int(datos["id_viaje"]),
        "id_reserva": int(datos["id_reserva"]),
        "id_conductor": str(datos["id_conductor"]),
        "id_pasajero": str(datos["id_pasajero"]),
        "calificacion": int(datos["calificacion"]),
        "comentario": str(comentario).strip() if comentario else None,
        "fecha_creacion": datetime.now(timezone.utc),
    }
    try:
        resultado = db["calificaciones_pasajeros"].insert_one(doc)
        doc["_id"] = str(resultado.inserted_id)
        return {"mensaje": "Calificación al pasajero guardada", "calificacion": doc}
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Ya calificaste a este pasajero en este recorrido.",
        )
    except PyMongoError as e:
        raise HTTPException(status_code=400, detail=f"Error en MongoDB: {str(e)}")


@app.get("/pasajeros/{pasajero_id}/calificaciones")
def get_calificaciones_pasajero(pasajero_id: str):
    cursor = (
        db["calificaciones_pasajeros"]
        .find({"id_pasajero": str(pasajero_id)})
        .sort("fecha_creacion", -1)
    )
    lista = [serializar_doc(c) for c in cursor]
    promedio = (
        round(sum(c["calificacion"] for c in lista) / len(lista), 2) if lista else None
    )
    return {
        "pasajero_id": pasajero_id,
        "promedio": promedio,
        "total": len(lista),
        "calificaciones": lista,
    }

@app.put("/resenas/{resena_id}/respuesta")
def put_respuesta_conductor(resena_id: str, datos: dict):
    oid = validar_oid(resena_id)
    actual = db["resenas"].find_one({"_id": oid})
    if not actual:
        raise HTTPException(status_code=404, detail="Reseña no encontrada")
    if actual.get("estado") == "eliminada":
        raise HTTPException(status_code=400, detail="No puedes responder una reseña eliminada")

    ahora = datetime.now(timezone.utc)
    ya_tenia = isinstance(actual.get("respuesta"), dict)
    respuesta_doc = {
        "texto": str(datos["texto"]).strip(),
        "fecha_respuesta": actual["respuesta"]["fecha_respuesta"] if ya_tenia else ahora,
        "fecha_edicion": ahora if ya_tenia else None,
    }
    db["resenas"].update_one({"_id": oid}, {"$set": {"respuesta": respuesta_doc}})
    return {"mensaje": "Respuesta guardada"}

@app.delete("/conductores/{conductor_id}/resenas/{resena_id}")
def delete_resena_conductor(conductor_id: str, resena_id: str):
    oid = validar_oid(resena_id)
    res = db["resenas"].update_one(
        {"_id": oid, "conductor.documento_identidad": str(conductor_id)},
        {
            "$set": {
                "estado": "eliminada",
                "fecha_eliminacion": datetime.now(timezone.utc),
            }
        },
    )
    if res.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Reseña no encontrada o no pertenece a este conductor.",
        )
    return {"mensaje": "Reseña eliminada por políticas"}


@app.get("/conductores/{conductor_id}/historial")
def get_historial_conductor(conductor_id: str, orden: str = Query("fecha")):
    campo_orden = "calificacion" if orden == "calificacion" else "fecha_creacion"
    cursor = (
        db["resenas"]
        .find({"conductor.documento_identidad": str(conductor_id)})
        .sort([(campo_orden, -1), ("fecha_creacion", -1)])
    )
    lista = []
    for r in cursor:
        doc = serializar_doc(r)
        doc["respondida"] = isinstance(doc.get("respuesta"), dict)
        lista.append(doc)
    return {"conductor_id": conductor_id, "total": len(lista), "resenas": lista}

@app.get("/reportes/rfc1")
def get_rfc1(
    fecha_inicio: str = "2026-01-01",
    fecha_fin: str = "2027-01-01",
    zona: str = "",
):
    filtro = {
        "estado": {"$in": ["publicada", "destacada"]},
        "fecha_creacion": {
            "$gte": parsear_fecha(fecha_inicio),
            "$lt": parsear_fecha(fecha_fin),
        },
    }
    if zona and zona.strip() and zona.upper() != "TODAS":
        filtro["conductor.zona_tarifaria_origen"] = zona.strip()

    pipeline = [
        {"$match": filtro},
        {
            "$group": {
                "_id": "$conductor.documento_identidad",
                "conductor": {"$first": "$conductor.nombre"},
                "zona": {"$first": "$conductor.zona_tarifaria_origen"},
                "promedio": {"$avg": "$calificacion"},
                "total_resenas": {"$sum": 1},
            }
        },
        {"$sort": {"promedio": -1, "total_resenas": -1}},
        {"$limit": 10},
        {
            "$project": {
                "_id": 0,
                "conductor_id": "$_id",
                "conductor": 1,
                "zona": 1,
                "promedio": {"$round": ["$promedio", 2]},
                "total_resenas": 1,
            }
        },
    ]
    return list(db["resenas"].aggregate(pipeline))

@app.get("/reportes/rfc2/{conductor_id}")
def get_rfc2(conductor_id: str, anio: int = 2026):
    inicio = datetime(anio, 1, 1, tzinfo=timezone.utc)
    fin = datetime(anio + 1, 1, 1, tzinfo=timezone.utc)
    pipeline = [
        {
            "$match": {
                "conductor.documento_identidad": str(conductor_id),
                "estado": {"$in": ["publicada", "destacada"]},
                "fecha_creacion": {"$gte": inicio, "$lt": fin},
            }
        },
        {
            "$group": {
                "_id": {"$month": "$fecha_creacion"},
                "conductor": {"$first": "$conductor.nombre"},
                "promedio": {"$avg": "$calificacion"},
                "total_resenas": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
        {
            "$project": {
                "_id": 0,
                "conductor": 1,
                "mes": "$_id",
                "promedio": {"$round": ["$promedio", 2]},
                "total_resenas": 1,
            }
        },
    ]
    return list(db["resenas"].aggregate(pipeline))


@app.get("/reportes/rfc3")
def get_rfc3(universidad: str = "Uniandes"):
    pipeline = [
        {"$match": {"estado": {"$in": ["publicada", "destacada"]}}},
        {
            "$group": {
                "_id": "$conductor.documento_identidad",
                "conductor": {"$first": "$conductor.nombre"},
                "universidad": {"$first": "$conductor.universidad"},
                "zona": {"$first": "$conductor.zona_tarifaria_origen"},
                "suma": {"$sum": "$calificacion"},
                "total_resenas": {"$sum": 1},
                "con_respuesta": {
                    "$sum": {
                        "$cond": [{"$eq": [{"$type": "$respuesta"}, "object"]}, 1, 0]
                    }
                },
            }
        },
        {
            "$setWindowFields": {
                "partitionBy": "$zona",
                "output": {
                    "suma_zona": {"$sum": "$suma"},
                    "total_zona": {"$sum": "$total_resenas"},
                },
            }
        },
        {"$match": {"universidad": universidad}},
        {
            "$project": {
                "_id": 0,
                "conductor_id": "$_id",
                "conductor": 1,
                "universidad": 1,
                "zona": 1,
                "promedio": {"$round": [{"$divide": ["$suma", "$total_resenas"]}, 2]},
                "total_resenas": 1,
                "porcentaje_respuesta": {
                    "$round": [
                        {
                            "$multiply": [
                                {"$divide": ["$con_respuesta", "$total_resenas"]},
                                100,
                            ]
                        },
                        2,
                    ]
                },
                "promedio_zonal": {
                    "$round": [{"$divide": ["$suma_zona", "$total_zona"]}, 2]
                },
                "por_debajo_zonal": {
                    "$lt": [
                        {"$divide": ["$suma", "$total_resenas"]},
                        {"$divide": ["$suma_zona", "$total_zona"]},
                    ]
                },
            }
        },
        {"$sort": {"promedio": 1}},
    ]
    return list(db["resenas"].aggregate(pipeline))

@app.get("/analitica/rfa1/{conductor_id}")
def get_rfa1(
    conductor_id: str,
    fecha_inicio: str = "2026-01-01",
    fecha_fin: str = "2027-01-01",
):
    pipeline = [
        {
            "$match": {
                "conductor.documento_identidad": str(conductor_id),
                "fecha_creacion": {
                    "$gte": parsear_fecha(fecha_inicio),
                    "$lt": parsear_fecha(fecha_fin),
                },
            }
        },
        {
            "$facet": {
                "indicadores": [
                    {
                        "$group": {
                            "_id": "$conductor.documento_identidad",
                            "conductor": {"$first": "$conductor.nombre"},
                            "suma_publicadas": {
                                "$sum": {
                                    "$cond": [
                                        {"$ne": ["$estado", "eliminada"]},
                                        "$calificacion",
                                        0,
                                    ]
                                }
                            },
                            "total_publicadas": {
                                "$sum": {
                                    "$cond": [
                                        {"$ne": ["$estado", "eliminada"]},
                                        1,
                                        0,
                                    ]
                                }
                            },
                            "con_respuesta": {
                                "$sum": {
                                    "$cond": [
                                        {
                                            "$and": [
                                                {"$ne": ["$estado", "eliminada"]},
                                                {
                                                    "$eq": [
                                                        {"$type": "$respuesta"},
                                                        "object",
                                                    ]
                                                },
                                            ]
                                        },
                                        1,
                                        0,
                                    ]
                                }
                            },
                            "eliminadas": {
                                "$sum": {
                                    "$cond": [{"$eq": ["$estado", "eliminada"]}, 1, 0]
                                }
                            },
                        }
                    },
                    {
                        "$project": {
                            "_id": 0,
                            "conductor": 1,
                            "promedio_general": {
                                "$cond": [
                                    {"$gt": ["$total_publicadas", 0]},
                                    {
                                        "$round": [
                                            {
                                                "$divide": [
                                                    "$suma_publicadas",
                                                    "$total_publicadas",
                                                ]
                                            },
                                            2,
                                        ]
                                    },
                                    0,
                                ]
                            },
                            "total_resenas": "$total_publicadas",
                            "porcentaje_respondidas": {
                                "$cond": [
                                    {"$gt": ["$total_publicadas", 0]},
                                    {
                                        "$round": [
                                            {
                                                "$multiply": [
                                                    {
                                                        "$divide": [
                                                            "$con_respuesta",
                                                            "$total_publicadas",
                                                        ]
                                                    },
                                                    100,
                                                ]
                                            },
                                            2,
                                        ]
                                    },
                                    0,
                                ]
                            },
                            "eliminadas": 1,
                        }
                    },
                ],
                "evolucion": [
                    {"$match": {"estado": {"$ne": "eliminada"}}},
                    {
                        "$group": {
                            "_id": {
                                "$dateToString": {
                                    "format": "%Y-%m",
                                    "date": "$fecha_creacion",
                                }
                            },
                            "promedio": {"$avg": "$calificacion"},
                            "total_resenas": {"$sum": 1},
                        }
                    },
                    {"$sort": {"_id": 1}},
                    {
                        "$project": {
                            "_id": 0,
                            "mes": "$_id",
                            "promedio": {"$round": ["$promedio", 2]},
                            "total_resenas": 1,
                        }
                    },
                ],
            }
        },
    ]
    res = list(db["resenas"].aggregate(pipeline))
    return res[0] if res else {"indicadores": [], "evolucion": []}

@app.get("/analitica/rfa2/{pasajero_id}")
def get_rfa2(
    pasajero_id: str,
    fecha_inicio: str = "2026-01-01",
    fecha_fin: str = "2027-01-01",
):
    f_ini = parsear_fecha(fecha_inicio)
    f_fin = parsear_fecha(fecha_fin)
    pipeline = [
        {
            "$match": {
                "pasajero.documento_identidad": str(pasajero_id),
                "estado": {"$ne": "eliminada"},
                "fecha_creacion": {"$gte": f_ini, "$lt": f_fin},
            }
        },
        {
            "$group": {
                "_id": "$pasajero.documento_identidad",
                "pasajero": {"$first": "$pasajero.nombre"},
                "total_escritas": {"$sum": 1},
                "suma": {"$sum": "$calificacion"},
                "con_respuesta": {
                    "$sum": {
                        "$cond": [{"$eq": [{"$type": "$respuesta"}, "object"]}, 1, 0]
                    }
                },
            }
        },
        {
            "$lookup": {
                "from": "calificaciones_pasajeros",
                "let": {"idp": "$_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {"$eq": ["$id_pasajero", "$$idp"]},
                            "fecha_creacion": {"$gte": f_ini, "$lt": f_fin},
                        }
                    },
                    {
                        "$group": {
                            "_id": None,
                            "suma": {"$sum": "$calificacion"},
                            "total": {"$sum": 1},
                        }
                    },
                ],
                "as": "recibidas",
            }
        },
        {
            "$project": {
                "_id": 0,
                "pasajero": 1,
                "total_escritas": 1,
                "promedio_otorgado": {
                    "$round": [{"$divide": ["$suma", "$total_escritas"]}, 2]
                },
                "con_respuesta": 1,
                "calificaciones_recibidas": {
                    "$ifNull": [{"$first": "$recibidas.total"}, 0]
                },
                "promedio_recibido": {
                    "$cond": [
                        {"$gt": [{"$ifNull": [{"$first": "$recibidas.total"}, 0]}, 0]},
                        {
                            "$round": [
                                {
                                    "$divide": [
                                        {"$first": "$recibidas.suma"},
                                        {"$first": "$recibidas.total"},
                                    ]
                                },
                                2,
                            ]
                        },
                        0,
                    ]
                },
            }
        },
    ]
    res = list(db["resenas"].aggregate(pipeline))
    if res:
        return res[0]

    califs = list(
        db["calificaciones_pasajeros"].find(
            {
                "id_pasajero": str(pasajero_id),
                "fecha_creacion": {"$gte": f_ini, "$lt": f_fin},
            }
        )
    )
    prom_rec = (
        round(sum(c["calificacion"] for c in califs) / len(califs), 2)
        if califs
        else 0
    )
    return {
        "pasajero": pasajero_id,
        "total_escritas": 0,
        "promedio_otorgado": 0,
        "con_respuesta": 0,
        "calificaciones_recibidas": len(califs),
        "promedio_recibido": prom_rec,
    }
