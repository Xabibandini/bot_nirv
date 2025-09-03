import numpy as np
from PIL import Image
import io
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

def create_vegetation_colormap():
    """
    Crea un mapa de colores tipo NDVI/vegetación continuo
    """
    # Definir colores para la rampa (de bajo a alto)
    colors = [
        [0.165, 0.0, 0.0],      # Rojo oscuro (bajo)
        [0.210, 0.0, 0.0],      # Rojo
        [1.0, 0.392, 0.0],      # Naranja
        [1.0, 0.784, 0.0],      # Amarillo-naranja
        [0.784, 1.0, 0.0],      # Amarillo-verde
        [0.392, 1.0, 0.0],      # Verde claro
        [0.0, 1.0, 0.0],        # Verde
        [0.0, 0.784, 0.0],      # Verde oscuro
        [0.0, 0.392, 0.784]     # Azul-verde (alto)
    ]
    
    # Crear colormap continuo
    cmap = LinearSegmentedColormap.from_list('vegetation_ndvi', colors, N=256)
    return cmap

def apply_colormap_with_histogram(data, cmap, percentile=10):
    """
    Aplica colormap basado en el histograma, excluyendo percentiles extremos
    """
    # Crear máscara para valores válidos (no NaN, no infinitos)
    valid_mask = np.isfinite(data)
    
    if np.any(valid_mask):
        # Obtener valores válidos
        valid_data = data[valid_mask]
        
        # Calcular percentiles para excluir extremos (90% del histograma)
        lower_bound = np.percentile(valid_data, percentile)
        upper_bound = np.percentile(valid_data, 100 - percentile)
        
        print(f"📊 Rango del histograma (90%): [{lower_bound:.3f}, {upper_bound:.3f}]")
        
        # Recortar datos a los percentiles
        clipped_data = np.clip(data, lower_bound, upper_bound)
        
        # Normalizar al rango [0, 1]
        if upper_bound > lower_bound:
            normalized = (clipped_data - lower_bound) / (upper_bound - lower_bound)
        else:
            normalized = np.zeros_like(clipped_data)
        
        # Aplicar colormap de matplotlib
        colored_data = (cmap(normalized)[:, :, :3] * 255).astype(np.uint8)
        
        return colored_data, lower_bound, upper_bound
    
    else:
        # Si no hay datos válidos, devolver imagen negra
        colored_data = np.zeros((data.shape[0], data.shape[1], 3), dtype=np.uint8)
        return colored_data, 0, 0

def is_vegetation_color(R, G, B):
    """
    Detecta si un píxel está en el rango de colores de vegetación
    """
    # Convertir a float para cálculos
    R = R.astype(float)
    G = G.astype(float)
    B = B.astype(float)
    
    # Calcular índices simples para detección
    brightness = (R + G + B) / 3.0
    green_excess = G - R
    green_ratio = G / (R + 1)  # +1 para evitar división por cero
    
    # Crear máscara para vegetación y suelos
    vegetation_mask = (green_excess > 20) & (green_ratio > 0.8) & (brightness > 30)
    soil_mask = (R > G) & (R > B) & (brightness > 50) & (brightness < 200)
    
    return vegetation_mask | soil_mask

def rgb_nirv_index(image_data):
    """
    Procesa una imagen y calcula el índice RGB-NIRv con colormap continuo
    """
    try:
        print("🔍 Iniciando procesamiento de imagen...")
        
        # 1. Cargar la imagen
        if isinstance(image_data, bytes):
            img = Image.open(io.BytesIO(image_data)).convert('RGB')
        else:
            img = Image.open(image_data).convert('RGB')
        
        img_array = np.array(img)
        original_img = img_array.copy()
        print(f"📊 Tamaño de imagen: {img_array.shape}")
        
        # 2. Extraer canales
        R = img_array[:, :, 0]
        G = img_array[:, :, 1]
        B = img_array[:, :, 2]
        
        # 3. Crear máscara para áreas de interés
        print("🎯 Creando máscara de vegetación...")
        vegetation_mask = is_vegetation_color(R, G, B)
        print(f"📈 Píxeles a procesar: {np.sum(vegetation_mask)}/{vegetation_mask.size}")
        
        # 4. Calcular índice RGB-NIRv solo donde aplica
        R_float = R.astype(float)
        G_float = G.astype(float)
        B_float = B.astype(float)
        
        # Inicializar matriz de resultados
        rgb_nirv_values = np.full(R_float.shape, np.nan, dtype=float)
        
        if np.any(vegetation_mask):
            print("🧮 Calculando índice RGB-NIRv...")
            
            # Calcular componentes para áreas de interés
            I = (R_float[vegetation_mask] + G_float[vegetation_mask] + B_float[vegetation_mask]) / 3.0
            S = 1 - (np.minimum(R_float[vegetation_mask], 
                               np.minimum(G_float[vegetation_mask], B_float[vegetation_mask])) / (I + 1e-6))
            
            # Calcular índice RGB-NIRv
            rgb_nirv = (((G_float[vegetation_mask] - R_float[vegetation_mask]) / 
                        (G_float[vegetation_mask] + R_float[vegetation_mask] + 1e-6)) - 0.08) * \
                       G_float[vegetation_mask] * I * S
            
            rgb_nirv_values[vegetation_mask] = rgb_nirv
        
        # 5. Crear colormap y aplicar
        print("🎨 Aplicando rampa de colores continua...")
        cmap = create_vegetation_colormap()
        colored_nirv, lower_bound, upper_bound = apply_colormap_with_histogram(rgb_nirv_values, cmap, percentile=5)
        
        # 6. Combinar con imagen original (solo aplicar donde hay vegetación)
        final_image = original_img.copy()
        final_image[vegetation_mask] = colored_nirv[vegetation_mask]
        
        # 7. Guardar resultado
        final_img = Image.fromarray(final_image)
        img_buffer = io.BytesIO()
        final_img.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        print(f"✅ Procesamiento completado. Rango: [{lower_bound:.3f}, {upper_bound:.3f}]")
        return img_buffer.getvalue()
        
    except Exception as e:
        print(f"❌ Error en procesamiento: {str(e)}")
        raise Exception(f"Error procesando imagen: {str(e)}")

def create_ndvi_colorbar():
    """Crea una barra de colores NDVI usando matplotlib"""
    try:
        # Crear figura con matplotlib
        fig, ax = plt.subplots(figsize=(2, 6))
        fig.subplots_adjust(right=0.5)
        
        # Crear gradiente
        gradient = np.linspace(0, 1, 256).reshape(256, 1)
        
        # Aplicar colormap
        cmap = create_vegetation_colormap()
        ax.imshow(gradient, aspect='auto', cmap=cmap, origin='lower')
        
        # Configurar ejes
        ax.set_ylabel('Valor del índice')
        ax.set_yticks([0, 128, 255])
        ax.set_yticklabels(['Bajo', 'Medio', 'Alto'])
        ax.set_xticks([])
        
        # Guardar en buffer
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', bbox_inches='tight', dpi=100)
        buffer.seek(0)
        plt.close(fig)
        
        return buffer.getvalue()
        
    except Exception as e:
        print(f"Error creando colorbar: {e}")
        # Fallback simple
        img = Image.new('RGB', (100, 256), color='red')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        return buffer.getvalue()