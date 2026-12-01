db.resenas.aggregate([
  {
    $match: {
      "conductor.documento_identidad": "1001",
      fecha_creacion: {
        $gte: new Date("2026-01-01"),
        $lt: new Date("2027-01-01")
      }
    }
  },
  {
    $facet: {
      indicadores: [
        {
          $group: {
            _id: "$conductor.documento_identidad",
            conductor: { $first: "$conductor.nombre" },
            suma_publicadas: {
              $sum: { $cond: [{ $ne: ["$estado", "eliminada"] }, "$calificacion", 0] }
            },
            total_publicadas: {
              $sum: { $cond: [{ $ne: ["$estado", "eliminada"] }, 1, 0] }
            },
            con_respuesta: {
              $sum: {
                $cond: [
                  { $and: [{ $ne: ["$estado", "eliminada"] }, { $eq: [{ $type: "$respuesta" }, "object"] }] },
                  1,
                  0
                ]
              }
            },
            eliminadas: {
              $sum: { $cond: [{ $eq: ["$estado", "eliminada"] }, 1, 0] }
            }
          }
        },
        {
          $project: {
            _id: 0,
            conductor: 1,
            promedio_general: { $round: [{ $divide: ["$suma_publicadas", "$total_publicadas"] }, 2] },
            total_resenas: "$total_publicadas",
            porcentaje_respondidas: {
              $round: [{ $multiply: [{ $divide: ["$con_respuesta", "$total_publicadas"] }, 100] }, 2]
            },
            eliminadas: 1
          }
        }
      ],
      evolucion: [
        { $match: { estado: { $ne: "eliminada" } } },
        {
          $group: {
            _id: { $dateToString: { format: "%Y-%m", date: "$fecha_creacion" } },
            promedio: { $avg: "$calificacion" },
            total_resenas: { $sum: 1 }
          }
        },
        { $sort: { _id: 1 } },
        {
          $project: {
            _id: 0,
            mes: "$_id",
            promedio: { $round: ["$promedio", 2] },
            total_resenas: 1
          }
        }
      ]
    }
  }
])
