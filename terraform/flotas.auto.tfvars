flotas = {
  top_vehiculos = {
    entidad         = "vehiculo"
    metrica         = "peticiones_atendidas"
    agregacion      = "top_n"
    n               = 50
    ventana         = "ultimos_90_dias"
    umbral_revision = 0.80
    schedule        = "0 6 * * *"
  }
  promedio_anual_producto = {
    entidad         = "producto"
    metrica         = "peticiones_atendidas"
    agregacion      = "promedio_anual"
    ventana         = "2025"
    umbral          = 1200
    umbral_revision = 0.85
    schedule        = "0 7 * * 1"
  }
  operador_atipico = {
    entidad         = "operador"
    metrica         = "peticiones_atendidas"
    agregacion      = "z_score"
    ventana         = "ultimos_12_meses"
    umbral          = 2.5
    umbral_revision = 0.75
    schedule        = "30 6 * * *"
  }
  concentracion_accion = {
    entidad         = "operador"
    metrica         = "acciones_A"
    agregacion      = "concentracion"
    ventana         = "2025"
    umbral          = 0.6
    umbral_revision = 0.80
    schedule        = "0 8 * * 1"
  }
}
