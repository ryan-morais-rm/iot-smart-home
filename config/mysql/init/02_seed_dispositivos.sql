USE seguranca_residencial;

-- Carga Inicial de Dispositivos do Projeto
INSERT INTO dispositivos (nome, tipo, zona, ip_rede, mac_address, status) VALUES
('Câmera 01 Frontal Turret', 'CAMERA_IA', 'FRENTE', '192.168.20.11', '00:1A:2B:3C:4D:11', 'ONLINE'),
('Câmera 02 Lateral Corredor', 'CAMERA_IA', 'CORREDOR_LAT_ESQ', '192.168.20.12', '00:1A:2B:3C:4D:12', 'ONLINE'),
('Câmera 03 Fundos Direita', 'CAMERA_IA', 'FUNDOS_CENTRO', '192.168.20.13', '00:1A:2B:3C:4D:13', 'ONLINE'),
('Câmera 04 Fundos PTZ AutoTracking', 'CAMERA_IA', 'FUNDOS_ESQUERDA', '192.168.20.14', '00:1A:2B:3C:4D:14', 'ONLINE'),
('Sensor Barreira IVA Muro Fundos Esq', 'SENSOR_IVA', 'FUNDOS_ESQUERDA', '192.168.30.21', 'A0:B1:C2:D3:E4:01', 'ONLINE'),
('Sensor Barreira IVA Muro Fundos Centro', 'SENSOR_IVA', 'FUNDOS_CENTRO', '192.168.30.22', 'A0:B1:C2:D3:E4:02', 'ONLINE'),
('Sensor PIR Corredor Lateral Dir', 'SENSOR_PIR', 'CORREDOR_LAT_DIR', '192.168.30.23', 'A0:B1:C2:D3:E4:03', 'ONLINE'),
('Corneta IP SIP Externa Fanvil', 'CORNETA_SIP', 'FUNDOS_CENTRO', '192.168.40.31', '00:50:56:A1:B2:C3', 'ONLINE'),
('Refletor Estroboscópio RGBW Fundos', 'HOLOFOTE', 'FUNDOS_ESQUERDA', '192.168.30.41', 'CC:22:3D:E4:5F:66', 'ONLINE');
