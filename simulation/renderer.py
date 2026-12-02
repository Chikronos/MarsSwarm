import random
import pygame
from environment.world import World
from environment.terrain import Terrain
from environment.resources import ResourceType
from simulation.engine import Simulation
from decision.belief import STATES, entropy

BG=(22,23,30); PANEL=(32,35,44); TEXT=(232,234,240); MUTED=(167,176,191)
ICE=(101,205,239); MINERAL=(236,189,83); GREEN=(117,221,158); PURPLE=(194,154,242)
COLORS={Terrain.NORMAL:(167,89,58),Terrain.ROCKY:(124,78,65),Terrain.OBSTACLE:(62,56,59)}
ROLE={'explorador':GREEN,'extractor':MINERAL,'dron':PURPLE}


def run(sim, frame_limit=None):
    pygame.init()
    try:
        screen=pygame.display.set_mode((1180,860))
        pygame.display.set_caption('MarsSwarm v1.0 | Planificacion y coordinacion')
        clock=pygame.time.Clock()
        fonts={n:pygame.font.SysFont('Arial',n,bold=(n==26)) for n in (13,15,17,20,26)}
        w=sim.world; cell=min(660//w.config.width,660//w.config.height); ox,oy=24,58
        gw,gh=cell*w.config.width,cell*w.config.height
        speeds=[1,2,5,10,20]; speed=2; paused=False; running=True; accum=0.; selected=w.base
        index=0; belief_view=False; show_resources=True; show_storms=True; frames=0

        def label(s,x,y,color=TEXT,size=15):
            screen.blit(fonts[size].render(str(s),True,color),(x,y))

        def bar(x,y,width,value,color):
            pygame.draw.rect(screen,(52,57,70),(x,y,width,7),border_radius=3)
            if value>0: pygame.draw.rect(screen,color,(x,y,max(1,int(width*min(1,value))),7),border_radius=3)

        while running:
            dt=min(clock.tick(60)/1000,.2)
            for ev in pygame.event.get():
                if ev.type==pygame.QUIT: running=False
                elif ev.type==pygame.KEYDOWN:
                    k=ev.key
                    if k==pygame.K_ESCAPE: running=False
                    elif k==pygame.K_SPACE: paused=not paused; accum=0.
                    elif k in (pygame.K_PLUS,pygame.K_EQUALS,pygame.K_KP_PLUS,pygame.K_UP): speed=min(len(speeds)-1,speed+1)
                    elif k in (pygame.K_MINUS,pygame.K_KP_MINUS,pygame.K_DOWN): speed=max(0,speed-1)
                    elif k in (pygame.K_r,pygame.K_n):
                        seed=w.seed if k==pygame.K_r else random.SystemRandom().randrange(2**31)
                        sim=Simulation(World(w.config,seed),policy=sim.policy); w=sim.world; selected=w.base; accum=0.; index=0
                    elif k==pygame.K_h: show_resources=not show_resources
                    elif k==pygame.K_t: show_storms=not show_storms
                    elif k==pygame.K_b: belief_view=not belief_view
                    elif k==pygame.K_TAB: index=(index+1)%len(sim.agents)
                    elif pygame.K_1<=k<=pygame.K_7: index=k-pygame.K_1
                    elif k==pygame.K_PERIOD and paused: sim.step()
                elif ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                    mx,my=ev.pos; p=((mx-ox)//cell,(my-oy)//cell)
                    if w.in_bounds(p): selected=p
            if not running: break
            if not paused and not w.finished:
                accum+=dt; interval=1/speeds[speed]
                while accum>=interval and not w.finished: sim.step(); accum-=interval
            agent=sim.agents[index]
            screen.fill(BG)
            label('MARS SWARM  /  SIMULACION',24,15,size=26)
            label('v1.0 | '+sim.policy.upper(),495,23,MUTED,15)
            for p,data in w.cells.items():
                x,y=p; rect=pygame.Rect(ox+x*cell,oy+y*cell,cell-1,cell-1)
                if belief_view:
                    if agent.known.get(p) is False: color=COLORS[Terrain.OBSTACLE]
                    elif p not in agent.beliefs.values: color=(65,67,78)
                    else:
                        b=agent.beliefs.at(p)
                        color=tuple(int(b[0]*a+b[1]*i+b[2]*m) for a,i,m in zip((111,74,63),ICE,MINERAL))
                else: color=COLORS[data.terrain]
                pygame.draw.rect(screen,color,rect,border_radius=2)
                if not belief_view and data.terrain is Terrain.OBSTACLE:
                    pygame.draw.polygon(screen,(103,94,94),[(rect.left+4,rect.bottom-5),(rect.centerx,rect.top+5),(rect.right-4,rect.bottom-5)])
                if not belief_view and show_resources and p in w.deposits:
                    dep=w.deposits[p]; c=ICE if dep.kind is ResourceType.ICE else MINERAL; cx,cy=rect.center
                    pygame.draw.polygon(screen,c,[(cx,cy-8),(cx+8,cy),(cx,cy+8),(cx-8,cy)])
                    pygame.draw.rect(screen,c,(rect.left+4,rect.bottom-4,max(1,int((cell-9)*dep.amount/w.config.max_resource)),2))
                weather=agent.weather.get(p)
                storm=(weather is not None and weather[1] and w.turn-weather[0]<=3) if belief_view else w.weather.storm_at(*p)
                if not belief_view and data.beacon>.1: pygame.draw.circle(screen,(90,210,140),rect.center,max(2,int(5*data.beacon)),1)
                if show_storms and storm: pygame.draw.rect(screen,(239,193,134),rect,2,border_radius=2)
            bx,by=w.base; rect=pygame.Rect(ox+bx*cell+2,oy+by*cell+2,cell-5,cell-5)
            pygame.draw.rect(screen,(37,87,63),rect,border_radius=4); label('B',rect.x+3,rect.y+1,GREEN,13)
            # Arrange co-located robots in separate slots; do not hide stacked agents.
            groups={}
            for a in sim.agents: groups.setdefault(a.pos,[]).append(a)
            for p,group in groups.items():
                if belief_view and agent not in group: continue
                for j,a in enumerate(group):
                    if belief_view and a is not agent: continue
                    n=len(group) if not belief_view else 1; slot=j if not belief_view else 0
                    x=ox+p[0]*cell; y=oy+p[1]*cell
                    cx=x+cell//2 if n==1 else x+5+(slot%3)*(cell-10)//2
                    cy=y+cell//2 if n==1 else y+5+(slot//3)*(cell-10)//2
                    radius=10 if n==1 else 5
                    c=ROLE[a.role] if a.active else (100,100,105)
                    pygame.draw.circle(screen,c,(cx,cy),radius)
                    if a is agent: pygame.draw.circle(screen,TEXT,(cx,cy),radius+2,1)
                    if n==1:
                        marker=fonts[13].render(a.id.replace('-',''),True,(20,25,28)); screen.blit(marker,marker.get_rect(center=(cx,cy)))
            sx,sy=selected; pygame.draw.rect(screen,TEXT,(ox+sx*cell,oy+sy*cell,cell-1,cell-1),2)
            label('Vista: '+(f'creencias de {agent.id}' if belief_view else 'estado real (solo observador)'),24,oy+gh+8,TEXT,17)
            for i,(name,c) in enumerate([('Explorador',GREEN),('Extractor',MINERAL),('Dron',PURPLE),('Hielo',ICE),('Base B',(37,87,63))]):
                x=24+i*132; pygame.draw.rect(screen,c,(x,oy+gh+37,11,11)); label(name,x+15,oy+gh+34,MUTED,13)
            if agent.plan_values:
                label('Ultima utilidad local: '+ ' | '.join(f'{k}: {v:.2f}' for k,v in agent.plan_values.items()),24,oy+gh+62,TEXT,15)
            label('Balizas: circulos verdes | decisiones locales, sin mapa global',24,oy+gh+85,MUTED,13)
            px=710; pygame.draw.rect(screen,PANEL,(px,58,450,782),border_radius=10)
            x=px+15
            label('MISION',x,69,size=20)
            status='FINALIZADA' if w.finished else 'PAUSA' if paused else 'EN EJECUCION'
            label(f'{status} | T {w.turn}/{w.config.max_turns} | seed {w.seed} | {speeds[speed]} t/s',x,95,GREEN,15)
            label(f'Terraformacion {sim.progress:.2f}% | T {w.temperature:.2f} C | P {w.pressure:.3f} kPa',x,119,size=15); bar(x,141,420,sim.progress/100,GREEN)
            label(f'Procesado: hielo {sim.processor.processed["hielo"]} / mineral {sim.processor.processed["mineral"]}',x,156)
            label(f'Escaneos {sim.scan_count} | celdas {len(sim.scanned)} | perforaciones vacias {sim.false_drills}',x,177,MUTED,13)
            label('ROBOTS  (TAB / 1-7)',x,204,size=17)
            for i,a in enumerate(sim.agents):
                yy=229+i*21
                if i==index: pygame.draw.rect(screen,(49,57,70),(x-4,yy-1,425,20),border_radius=3)
                label(a.id,x,yy,ROLE[a.role],13); label(a.last_action if a.active else 'inactivo',x+40,yy,MUTED,13)
                bar(x+116,yy+5,83,a.battery/100,ROLE[a.role]); label(f'{a.battery:.0f}%',x+203,yy,TEXT,13)
                label(f'C:{sum(a.cargo.values())} D:{a.wear:.0f} {a.pos}',x+254,yy,MUTED,13)
            label(f'CREENCIA DE {agent.id} EN {selected}',x,410,size=17)
            b=agent.beliefs.at(selected)
            for i,(name,c) in enumerate(zip(STATES,(MUTED,ICE,MINERAL))):
                yy=436+i*23; label(name,x,yy,c,15); bar(x+75,yy+5,248,b[i],c); label(f'{b[i]:.2%}',x+335,yy,TEXT,15)
            label(f'Entropia: {entropy(b):.3f} bits | evidencias: {agent.beliefs.counts.get(selected,0)}',x,507,MUTED,13)
            if agent.last_observation:
                p,z,acc,before,after=agent.last_observation; idx=STATES.index(z)
                label(f'Ultimo escaneo propio {p}: {z} | fiabilidad {acc:.0%}',x,529,ICE,13)
                label(f'P({z}): {before[idx]:.2%} -> {after[idx]:.2%}',x,548,TEXT,15)
            else: label('Sin escaneos propios (recibe datos de exploradores).',x,529,MUTED,13)
            label(f'Contratos: {sum(a.contract.awards for a in sim.agents)} | gamma: {w.config.gamma} | {agent.contract.assignment[0] if agent.contract.assignment else "sin tarea"}',x,568,MUTED,13)
            label('EVENTOS RECIENTES',x,590,size=17)
            for i,line in enumerate(list(sim.log)[:4]): label(line,x,615+i*17,MUTED,13)
            label('CONTROLES',x,691,size=17)
            for i,line in enumerate(['ESPACIO pausa | . paso | +/- velocidad | ESC salir','B cambia vista real/creencias | clic: inspeccionar celda','TAB o 1-7 robot | H recursos | T tormentas','R misma semilla | N nuevo escenario']): label(line,x,715+i*20,MUTED,13)
            pygame.display.flip()
            frames+=1
            if frame_limit is not None and frames>=frame_limit: break
    finally:
        pygame.quit()
