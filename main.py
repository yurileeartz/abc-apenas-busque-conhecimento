from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
import sys

app = Ursina()

# --- BLINDAGEM DA JANELA E CONFIGURAÇÃO DE COR ---
window.color = color.black

# Destrói qualquer luz padrão do motor para nós controlarmos o breu
for e in scene.entities:
    if isinstance(e, DirectionalLight):
        destroy(e)

# --- VARIÁVEIS DE CONTROLE GLOBAL ---
livros_coletados = 0
total_livros = 11
livros_entities = []
jogo_ativo = False

video_playing = None
video_intro = None
musica_fundo = None
som_bilu_proximidade = None
passos_timer = 0

video_timer = 0
video_duration = 0
proximo_estado = None

# O jogo começa estritamente desligado no escuro absoluto
lanterna_ligada = False 

# =============================================================================
# 1. DECLARAÇÃO DOS ELEMENTOS DO CENÁRIO EM SPRITES 2D (SEM .OBJ)
# =============================================================================

scene.fog_color = color.black
scene.fog_density = 0.015          

# Chão robusto de 350 metros (Usa o modelo primitivo 'cube' interno da engine)
chao_fisico = Entity(
    model='cube',
    scale=(350, 10, 350),         
    position=(0, -5.0, 0),         
    texture='textures/grama_chao.png',
    texture_scale=(70, 70),        
    collider='box',                
    visible=True,
    unlit=True,                     
    enabled=False
)

# Abóbada Celeste (Usa o modelo primitivo 'sphere' interno da engine)
abobada_ceu = Entity(
    model='sphere',
    texture='textures/ceu_noturno.png',
    scale=195,                      
    double_sided=True,              
    color=color.black, 
    lit=False,                      
    enabled=False
)

# 🌙 A LUA IMUNE À NEBLINA
lua_sky = Entity(
    model='quad',
    texture='textures/lua.png',     
    scale=(25, 25),                 
    position=(0, 45, 0),            
    billboard=True,                 
    unlit=True,                     
    transparency='alpha_blending',   
    enabled=False                   
)
lua_sky.setShaderInput('fog', False)

# Entidade Pai do Cenário
cenario = Entity(enabled=False)

# =============================================================================
# 🌲 GERADOR DE VEGETAÇÃO COM DISTANCIAMENTO NATURAL (PURAMENTE 2D/PNG)
# =============================================================================

texturas_arvores = [
    'textures/arvore_cerrado1.png',
    'textures/arvore_cerrado2.png',
    'textures/arvore_cerrado3.png',
    'textures/arvore_cerrado4.png'
]

texturas_grama_alta = [
    'textures/grama_alta1.png', 
    'textures/grama_alta2.png', 
    'textures/grama_alta3.png',
    'textures/grama_alta4.png'
]

posicoes_ocupadas = []

def checar_ponto_livre(x, z, distancia_minima):
    for pos in posicoes_ocupadas:
        dist = ((pos[0] - x) ** 2 + (pos[1] - z) ** 2) ** 0.5
        if dist < distancia_minima:
            return False
    return True

# 🌲 1. Árvores Aleatórias Otimizadas (600 unidades em formato quad)
arvores_restantes = 600
tentativas_arvores = 0

while arvores_restantes > 0 and tentativas_arvores < 3000:
    tentativas_arvores += 1
    tree_x = random.randint(-160, 160)
    tree_z = random.randint(-160, 160)
    
    if abs(tree_x) > 12 and abs(tree_z) > 12:
        if checar_ponto_livre(tree_x, tree_z, 8.5):
            arvore_escolhida = random.choice(texturas_arvores)
            Entity(
                parent=cenario,
                model='quad',
                texture=arvore_escolhida,
                scale=(6.5, 10.5),              
                position=(tree_x, 5.25, tree_z),
                billboard=True,                
                collider='box',
                unlit=True,
                transparency='dual_mesh' 
            )
            posicoes_ocupadas.append((tree_x, tree_z))
            arvores_restantes -= 1

# 🌾 2. Moitas de Grama Otimizadas (350 unidades em formato quad)
gramas_restantes = 350
tentativas_gramas = 0

while gramas_restantes > 0 and tentativas_gramas < 2000:
    tentativas_gramas += 1
    grass_x = random.randint(-160, 160)
    grass_z = random.randint(-160, 160)
    
    if abs(grass_x) > 10 and abs(grass_z) > 10:
        if checar_ponto_livre(grass_x, grass_z, 6.0):
            textura_escolhida = random.choice(texturas_grama_alta)
            Entity(
                parent=cenario,
                model='quad',
                texture=textura_escolhida,
                scale=(5.5, 5.0), 
                position=(grass_x, 2.5, grass_z), 
                billboard=True,
                unlit=True,
                transparency='dual_mesh' 
            )
            posicoes_ocupadas.append((grass_x, grass_z))
            gramas_restantes -= 1


# O JOGADOR (Inicia travado para estabilizar o carregamento)
player = FirstPersonController(enabled=False)
player.position = (0, 1.5, 0) 
player.speed = 4.5
player.gravity = 0 

if player.cursor:
    player.cursor.enabled = False

# Luz Ambiente Mestra
luz_ambiente = AmbientLight(color=color.rgba(0, 0, 0, 255))

# 🔦 SISTEMA DE FILTROS SOBREPOSTOS DA LANTERNA
lanterna_filtro = Entity(
    parent=camera.ui,
    model='quad',
    texture='textures/vignette_slender.png', 
    scale=(2.0, 1.2),                        
    position=(0, 0, -1),                     
    transparency='alpha_blending',           
    color=color.white,
    enabled=False
)

tela_breu = Entity(
    parent=camera.ui,
    model='quad',
    color=color.black,
    scale=(2.0, 1.2),
    position=(0, 0, -2),                     
    enabled=False
)

lanterna_mesh = Entity(
    parent=camera.ui,
    model='quad',
    texture='textures/lanterna.png',
    scale=(0.55, 0.4),               
    position=(0.68, -0.42),          
    enabled=False
)

# 👽 O PERSEGUIDOR (ET BILU): Totalmente purificado para nascer apenas como Sprite PNG em 2D
bilu = Entity(
    model='quad', 
    texture='textures/bilu.png', # Carrega direto o seu asset de imagem
    scale=(2.2, 3.8), 
    position=(25, 1.9, 25), 
    billboard=True, 
    collider='box',
    unlit=True,
    transparency='alpha_blending',
    enabled=False
)

# --- SISTEMA DE LIVROS ---
posicoes_livros = [
    (-15, -20), (20, -35), (-35, 20), (40, 15), (-5, 45), (30, -5),
    (-45, -30), (45, -10), (-10, 35), (15, 50), (-25, -5)
]

for pos in posicoes_livros:
    item_livro = Entity(
        model='quad',
        texture='textures/livro.png', 
        scale=(0.8, 1.0),
        position=(pos[0], 0.5, pos[1]), 
        billboard=True,
        collider='box', 
        enabled=False,
        unlit=True,
        transparency='dual_mesh'
    )
    livros_entities.append(item_livro)


# =============================================================================
# 2. FUNÇÕES DE LÓGICA E GERENCIAMENTO DO JOGO
# =============================================================================

def resetar_jogo():
    global livros_coletados, jogo_ativo, musica_fundo, som_bilu_proximidade, passos_timer, lanterna_ligada
    
    livros_coletados = 0
    jogo_ativo = False
    passos_timer = 0
    lanterna_ligada = False 
    texto_contador.text = f'Conhecimento Absorvido: {livros_coletados} / {total_livros}'
    
    if musica_fundo: destroy(musica_fundo)
    if som_bilu_proximidade: destroy(som_bilu_proximidade)
    
    chao_fisico.disable()
    abobada_ceu.disable()
    lua_sky.disable()                
    cenario.disable()
    player.disable()
    player.gravity = 0 
    bilu.disable()
    lanterna_mesh.disable()
    lanterna_filtro.disable()
    tela_breu.disable()
    texto_contador.disable()
    
    for livro in livros_entities:
        livro.disable()
        
    player.position = (0, 1.5, 0)
    player.rotation = (0, 0, 0)
    
    player.camera_pivot.y = 2
    player.speed = 4.5
    
    luz_ambiente.color = color.rgba(0, 0, 0, 255)
    
    try: musica_fundo = Audio('ABCintromusic', loop=True, autoplay=True)
    except: pass
    
    mostrar_menu_start()

def checar_status_video():
    global video_playing, video_timer, video_duration, proximo_estado
    if video_playing:
        video_timer += time.dt
        if video_timer >= video_duration:
            video_playing.disable()
            destroy(video_playing)
            video_playing = None
            
            if proximo_estado == 'MENU':
                mostrar_menu_start()
            elif proximo_estado == 'RESTART':
                resetar_jogo()

def reproduzir_video(nome_arquivo, duracao, acao_posterior):
    global video_playing, video_timer, video_duration, proximo_estado
    caminho_video = f'{nome_arquivo}.mp4'
    video_timer = 0
    video_duration = duracao
    proximo_estado = acao_posterior
    try:
        video_ent = Entity(parent=camera.ui, model='quad', texture=caminho_video, scale=(1.78, 1))
        video_playing = video_ent
        return video_ent
    except:
        sys.exit()

def iniciar_sequencia_intro():
    global video_intro, musica_fundo
    try: musica_fundo = Audio('ABCintromusic', loop=True, autoplay=True)
    except: pass
    video_intro = reproduzir_video('ABCintro', duracao=8.0, acao_posterior='MENU')

def mostrar_menu_start():
    menu_capa.enable()
    botao_start.enable()
    mouse.locked = False

def clicar_jogar():
    global jogo_ativo, musica_fundo, som_bilu_proximidade, lanterna_ligada
    menu_capa.disable()
    botao_start.disable()
    
    if musica_fundo: destroy(musica_fundo)
    try:
        musica_fundo = Audio('ABCgamemusic', loop=True, autoplay=True)
        som_bilu_proximidade = Audio('vozbilu', loop=True, autoplay=True, volume=0)
    except: pass
    
    chao_fisico.enable()
    abobada_ceu.enable()
    lua_sky.enable()                 
    cenario.enable()
    
    # Previne rasteiras de carregamento liberando a gravidade apenas aqui
    player.position = (0, 1.5, 0)      
    player.rotation = (0, 0, 0)
    player.enable()                    
    player.gravity = 1                 
    
    bilu.enable()
    
    if player.cursor:
        player.cursor.enabled = False
    
    lanterna_ligada = False 
    lanterna_mesh.disable()
    lanterna_filtro.disable()
    tela_breu.enable()                     
    luz_ambiente.color = color.rgba(0, 0, 0, 255) 
    
    texto_contador.enable()
    for livro in livros_entities: livro.enable()
    mouse.locked = True
    jogo_ativo = True

def disparar_game_over():
    global jogo_ativo, musica_fundo, som_bilu_proximidade
    jogo_ativo = False
    if musica_fundo: destroy(musica_fundo)
    if som_bilu_proximidade: destroy(som_bilu_proximidade)
    player.disable()
    player.gravity = 0
    bilu.disable()
    lanterna_mesh.disable()
    lanterna_filtro.disable()
    tela_breu.disable()
    lua_sky.disable()
    texto_contador.disable()
    chao_fisico.disable()
    abobada_ceu.disable()
    for l in livros_entities: l.disable()
    
    try: Audio('ABCgameover_audio', loop=False, autoplay=True)
    except: pass
    
    reproduzir_video('ABCgameover', duracao=12.0, acao_posterior='RESTART')

def disparar_vitoria():
    global jogo_ativo, musica_fundo, som_bilu_proximidade
    jogo_ativo = False
    if musica_fundo: destroy(musica_fundo)
    if som_bilu_proximidade: destroy(som_bilu_proximidade)
    player.disable()
    player.gravity = 0
    bilu.disable()
    lanterna_mesh.disable()
    lanterna_filtro.disable()
    tela_breu.disable()
    lua_sky.disable()
    texto_contador.disable()
    chao_fisico.disable()
    abobada_ceu.disable()
    for l in livros_entities: l.disable()
    
    try: Audio('ABCzeramento_audio', loop=False, autoplay=True)
    except: pass
    
    reproduzir_video('ABCzeramento', duracao=14.0, acao_posterior='RESTART')

# --- INTERFACE DE MENU (UI) ---
try: menu_capa = Entity(parent=camera.ui, model='quad', texture='START_GAME', scale=(1.78, 1), enabled=False)
except: pass

botao_start = Button(text='INICIAR IGNORANCIA', color=color.rgba(0, 150, 0, 180), scale=(0.35, 0.08), position=(0, -0.32), on_click=clicar_jogar, enabled=False)
texto_contador = Text(text=f'Conhecimento Absorvido: {livros_coletados} / {total_livros}', position=(-0.82, 0.44), scale=2, color=color.green, enabled=False)

# --- CONTROLE REAL TIME DA LANTERNA E MECÂNICA DE AGACHAR ---
def input(key):
    global lanterna_ligada, jogo_ativo
    
    if jogo_ativo:
        if key == 'f' or key == 'left mouse down':
            lanterna_ligada = not lanterna_ligada
            
            if lanterna_ligada:
                lanterna_mesh.enable()
                tela_breu.disable()         
                lanterna_filtro.enable()    
                luz_ambiente.color = color.rgba(255, 255, 255, 255) 
            else:
                lanterna_mesh.disable()
                lanterna_filtro.disable()   
                tela_breu.enable()          
                luz_ambiente.color = color.rgba(0, 0, 0, 255) 

        # --- FUNÇÃO AGACHAR (CTRL) ---
        if key == 'control' or key == 'control up':
            if key == 'control':
                player.camera_pivot.y = 1.0  
                player.speed = 2.0           
            else:
                player.camera_pivot.y = 2.0  
                player.speed = 4.5           

# --- LOOP PRINCIPAL DE ATUALIZAÇÃO ---
def update():
    global livros_coletados, jogo_ativo, passos_timer, som_bilu_proximidade

    checar_status_video()

    if not jogo_ativo:
        return

    # 🌌 AMARRAÇÃO DO CÉU
    abobada_ceu.position = player.position
    lua_sky.position = player.position + Vec3(0, 45, 0)

    # Perseguição do ET Bilu
    direcao_perseguir = player.position - bilu.position
    direcao_perseguir.y = 0
    direcao_perseguir = direcao_perseguir.normalized()
    
    velocidade_atual_bilu = 1.2 + (livros_coletados * 0.4)
    
    if distance(player.position, bilu.position) > 120:
         bilu.position = (25, 1.9, 25)
         
    bilu.position += direcao_perseguir * velocidade_atual_bilu * time.dt

    pos_plana_player = Vec3(player.position.x, 0, player.position.z)
    pos_plana_bilu = Vec3(bilu.position.x, 0, bilu.position.z)
    distancia_bilu = distance(pos_plana_player, pos_plana_bilu)

    if som_bilu_proximidade:
        try: som_bilu_proximidade.volume = clamp(1.0 - (distancia_bilu / 30.0), 0.0, 1.0)
        except: pass

    if distancia_bilu < 2.2:
        disparar_game_over()

    if player.grounded and (held_keys['w'] or held_keys['a'] or held_keys['s'] or held_keys['d']):
        passos_timer += time.dt
        tempo_passo = 0.7 if held_keys['control'] else 0.45
        if passos_timer >= tempo_passo:
            try: Audio('passos', autoplay=True, volume=0.4 if held_keys['control'] else 0.6)
            except: pass
            passos_timer = 0
    else:
        passos_timer = 0

    for libro_obj in livros_entities:
        if libro_obj.enabled:
            pos_plana_livro = Vec3(libro_obj.position.x, 0, libro_obj.position.z)
            if distance(pos_plana_player, pos_plana_livro) < 2.5:
                libro_obj.disable()
                livros_coletados += 1
                texto_contador.text = f'Conhecimento Absorvido: {livros_coletados} / {total_livros}'
                try: Audio('somlivro', autoplay=True)
                except: pass
                if livros_coletados == total_livros:
                    disparar_vitoria()
iniciar_sequencia_intro()
app.run()