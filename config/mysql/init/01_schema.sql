-- DDL do Banco de Dados de Segurança Residencial Convergente
CREATE DATABASE IF NOT EXISTS seguranca_residencial CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE seguranca_residencial;

-- 1. Tabela de Dispositivos e Zonas
CREATE TABLE IF NOT EXISTS dispositivos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(80) NOT NULL,
    tipo ENUM('CAMERA_IA', 'SENSOR_IVA', 'SENSOR_PIR', 'CORNETA_SIP', 'HOLOFOTE') NOT NULL,
    zona ENUM('FRENTE', 'FUNDOS_CENTRO', 'FUNDOS_ESQUERDA', 'CORREDOR_LAT_DIR', 'CORREDOR_LAT_ESQ', 'INTERNO') NOT NULL,
    ip_rede VARCHAR(45) NULL,
    mac_address VARCHAR(17) NULL,
    status ENUM('ONLINE', 'OFFLINE', 'EM_FALHA') DEFAULT 'ONLINE',
    ultima_comunicacao DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Tabela de Ocorrências e Eventos
CREATE TABLE IF NOT EXISTS ocorrencias (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    data_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dispositivo_id INT NOT NULL,
    tipo_evento ENUM('MOVIMENTO_SUSPEITO', 'VIOLACAO_PERIMETRO', 'FALHA_ENERGIA', 'FALHA_INTERNET', 'TAMPER') NOT NULL,
    nivel_severidade TINYINT NOT NULL COMMENT '1: Baixo, 2: Médio, 3: Crítico/Invasão',
    caminho_snapshot VARCHAR(255) NULL,
    caminho_video VARCHAR(255) NULL,
    tamanho_evidencia_kb INT UNSIGNED DEFAULT 0,
    descricao TEXT NULL,
    INDEX idx_data_hora (data_hora),
    INDEX idx_severidade (nivel_severidade),
    CONSTRAINT fk_dispositivo FOREIGN KEY (dispositivo_id) REFERENCES dispositivos(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Tabela de Ações Tomadas e Comunicação
CREATE TABLE IF NOT EXISTS acoes_tomadas (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ocorrencia_id BIGINT NOT NULL,
    tipo_acao ENUM('DISSUASAO_VOZ_TTS', 'ESTROBO_LED', 'CHAMADA_SIP_URA', 'PUSH_NOTIFICATION', 'SMS_CONTINGENCIA') NOT NULL,
    data_hora_execucao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_execucao ENUM('SUCESSO', 'FALHA', 'SEM_RESPOSTA') DEFAULT 'SUCESSO',
    detalhes_acao VARCHAR(255) NULL,
    CONSTRAINT fk_ocorrencia FOREIGN KEY (ocorrencia_id) REFERENCES ocorrencias(id) ON DELETE CASCADE
) ENGINE=InnoDB;
