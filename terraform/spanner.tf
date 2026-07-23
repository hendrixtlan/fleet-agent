resource "google_spanner_instance" "grafo" {
  name             = "fraude-graph"
  config           = "regional-${var.region}"
  display_name     = "Grafo de fraude"
  processing_units = 100
  depends_on       = [google_project_service.apis]
}

resource "google_spanner_database" "fraude" {
  instance                 = google_spanner_instance.grafo.name
  name                     = "fraude"
  deletion_protection      = false # subir a true en prod
  version_retention_period = "3d"

  ddl = [
    # ── Nodos ──
    <<-SQL
      CREATE TABLE Operador (
        operador_id    STRING(64) NOT NULL,
        nombre         STRING(256),
        actualizado_en TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp=true)
      ) PRIMARY KEY (operador_id)
    SQL
    ,
    <<-SQL
      CREATE TABLE Activo (
        activo_id      STRING(64) NOT NULL,
        tipo_activo    STRING(32) NOT NULL,
        actualizado_en TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp=true)
      ) PRIMARY KEY (activo_id)
    SQL
    ,
    <<-SQL
      CREATE TABLE Corrida (
        corrida_id   STRING(128) NOT NULL,
        flota        STRING(64) NOT NULL,
        consulta     JSON,
        query_looker STRING(MAX),
        creado_en    TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp=true)
      ) PRIMARY KEY (corrida_id)
    SQL
    ,
    # ── Aristas (interleaved en el nodo origen para localidad) ──
    <<-SQL
      CREATE TABLE Ejecuto (
        operador_id STRING(64) NOT NULL,
        activo_id   STRING(64) NOT NULL,
        ts          TIMESTAMP NOT NULL,
        accion      STRING(64),
        tarea_id    STRING(64),
        props       JSON
      ) PRIMARY KEY (operador_id, activo_id, ts),
        INTERLEAVE IN PARENT Operador ON DELETE CASCADE
    SQL
    ,
    <<-SQL
      CREATE TABLE TurnoA (
        operador_id         STRING(64) NOT NULL,
        destino_operador_id STRING(64) NOT NULL,
        ts                  TIMESTAMP NOT NULL,
        tarea_id            STRING(64),
        props               JSON
      ) PRIMARY KEY (operador_id, destino_operador_id, ts),
        INTERLEAVE IN PARENT Operador ON DELETE CASCADE
    SQL
    ,
    <<-SQL
      CREATE TABLE Aplico (
        operador_id   STRING(64) NOT NULL,
        activo_id     STRING(64) NOT NULL,
        ts            TIMESTAMP NOT NULL,
        procedimiento STRING(128),
        props         JSON
      ) PRIMARY KEY (operador_id, activo_id, ts),
        INTERLEAVE IN PARENT Operador ON DELETE CASCADE
    SQL
    ,
    <<-SQL
      CREATE TABLE OperadorDetectado (
        operador_id STRING(64) NOT NULL,
        corrida_id  STRING(128) NOT NULL,
        score       FLOAT64,
        evidencia   JSON
      ) PRIMARY KEY (operador_id, corrida_id),
        INTERLEAVE IN PARENT Operador ON DELETE CASCADE
    SQL
    ,
    <<-SQL
      CREATE TABLE RevisionPendiente (
        corrida_id STRING(128) NOT NULL,
        patron     JSON,
        estado     STRING(32) NOT NULL,
        creado_en  TIMESTAMP NOT NULL OPTIONS (allow_commit_timestamp=true)
      ) PRIMARY KEY (corrida_id)
    SQL
    ,
    # ── El grafo de propiedades ──
    <<-SQL
      CREATE PROPERTY GRAPH GrafoFraude
        NODE TABLES (
          Operador,
          Activo,
          Corrida
        )
        EDGE TABLES (
          Ejecuto
            SOURCE KEY (operador_id) REFERENCES Operador (operador_id)
            DESTINATION KEY (activo_id) REFERENCES Activo (activo_id)
            LABEL EJECUTO,
          TurnoA
            SOURCE KEY (operador_id) REFERENCES Operador (operador_id)
            DESTINATION KEY (destino_operador_id) REFERENCES Operador (operador_id)
            LABEL TURNO_A,
          Aplico
            SOURCE KEY (operador_id) REFERENCES Operador (operador_id)
            DESTINATION KEY (activo_id) REFERENCES Activo (activo_id)
            LABEL APLICO,
          OperadorDetectado
            SOURCE KEY (operador_id) REFERENCES Operador (operador_id)
            DESTINATION KEY (corrida_id) REFERENCES Corrida (corrida_id)
            LABEL DETECTADO_EN
        )
    SQL
  ]
}
