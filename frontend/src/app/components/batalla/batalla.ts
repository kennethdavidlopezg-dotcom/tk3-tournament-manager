import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  DestroyRef,
  ElementRef,
  OnInit,
  computed,
  effect,
  inject,
  input,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  Accion,
  AccionesDisponibles,
  Batalla as BatallaModelo,
  Casilla,
  Estratagema,
  Evento,
  Repeticion,
  UnidadBatalla,
} from '../../models/batalla';
import { AuthService } from '../../services/auth.service';
import { BatallaService } from '../../services/batalla.service';
import { mensajeError } from '../../services/mensaje-error';
import { textoClaves } from '../../models/claves-arma';
import { SonidoService } from '../../services/sonido.service';
import { ComoSeJuega } from '../como-se-juega/como-se-juega';
import { Ataque, Tablero3d } from '../tablero-3d/tablero-3d';
import {
  ETIQUETA_ORDEN,
  motivoCorto,
  numeroUnidad,
  ordenSobre,
  vidaRestante,
} from '../tablero-3d/holograma';
import {
  BandejaDados,
  EtapaDados,
  Tirada,
  duracionTirada,
  etapasDe,
  tiradaDe,
} from './bandeja-dados';
import { Cubilete } from './cubilete';
import { ESTRATAGEMAS, MOTIVOS, centro, puntosHex, textoEvento } from './batalla-texto';

/** What touching an enemy does: the usual order, or a charge or grenade picked with a button. */
export type Modo = 'normal' | 'cargar' | 'granada';

const RADIO = 30;
const PASO_REPETICION = 700;
const CLAVE_VISTA = 'tk3-vista-3d';

@Component({
  selector: 'app-batalla',
  imports: [RouterLink, Tablero3d, ComoSeJuega, BandejaDados, Cubilete],
  templateUrl: './batalla.html',
  styleUrl: './batalla.scss',
})
export class Batalla implements OnInit {
  private readonly service = inject(BatallaService);
  private readonly auth = inject(AuthService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly anfitrion = inject<ElementRef<HTMLElement>>(ElementRef);
  protected readonly sonido = inject(SonidoService);

  /** Banner that sweeps across the table when a new turn starts. */
  protected readonly anuncio = signal<{ titulo: string; detalle: string; bando: number } | null>(
    null,
  );
  private temporizadorAnuncio?: ReturnType<typeof setTimeout>;
  protected readonly pantallaCompleta = signal(false);
  protected readonly rondas = [1, 2, 3, 4, 5];
  private readonly guia = viewChild<ElementRef<HTMLDialogElement>>('guia');

  constructor() {
    let ultimo = '';
    effect(() => {
      const b = this.batalla();
      if (!b || b.interrumpida || this.repeticion() || b.estado.estado !== 'en_juego') {
        return;
      }
      const { ronda, bando_activo } = b.estado;
      const turno = `${ronda}:${bando_activo}`;
      if (turno !== ultimo) {
        ultimo = turno;
        untracked(() => this.anunciar(ronda, bando_activo));
      }
    });
  }

  /** Route parameter. */
  readonly id = input.required<string>();

  protected readonly batalla = signal<BatallaModelo | null>(null);
  protected readonly seleccion = signal<string | null>(null);
  protected readonly acciones = signal<AccionesDisponibles | null>(null);
  protected readonly modo = signal<Modo>('normal');
  /** Spend a command point re-rolling a failed charge or advance. */
  protected readonly repetirConPm = signal(true);
  /** Dice of the latest roll, shown for a while in the tray. */
  protected readonly tirada = signal<Tirada | null>(null);
  /** Order waiting for the player to throw the dice in the cup. */
  protected readonly lanzando = signal<{
    accion: Extract<Accion, { lanzamiento?: string }>;
    titulo: string;
    previstos: number;
  } | null>(null);
  /** The thrown dice, once the server has rolled them. */
  protected readonly etapas = signal<EtapaDados[] | null>(null);
  private eventosTirada: Evento[] = [];
  /** Why the enemy just tapped cannot be shot. */
  protected readonly bloqueo = signal<string | null>(null);
  protected readonly tiradas = computed(() => {
    const t = this.tirada();
    return t ? [t] : [];
  });
  private temporizadorTirada?: ReturnType<typeof setTimeout>;
  protected readonly estratagemas = ESTRATAGEMAS;
  protected readonly etiquetaOrden = ETIQUETA_ORDEN;
  protected readonly motivoCorto = motivoCorto;
  protected readonly clavesArma = (a: { claves?: Parameters<typeof textoClaves>[0] }) =>
    textoClaves(a.claves);

  /** The actions as the board shows them: in charge or grenade mode, only those targets. */
  protected readonly accionesVista = computed<AccionesDisponibles | null>(() => {
    const a = this.acciones();
    const modo = this.modo();
    if (!a || modo === 'normal') {
      return a && { ...a, granada: [] };
    }
    return {
      ...a,
      mover: [],
      disparar: [],
      combatir: [],
      cargar: [],
      granada: [],
      sin_disparo: {},
      [modo]: a[modo] ?? [],
    };
  });
  protected readonly enviando = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly presentes = signal<number[]>([]);
  protected readonly conectado = signal(false);
  /** Latest attacks: a tracer from the attacker and a flash on the target, for a moment. */
  protected readonly ataques = signal<Ataque[]>([]);
  protected readonly impactadas = computed(() => new Set(this.ataques().map((a) => a.objetivo)));
  /** Holographic 3D table; the flat board stays as a lighter, keyboard-friendly view. */
  protected readonly vista3d = signal(leerVista());
  /** Unit hovered in the forces list, highlighted on the table. */
  protected readonly resaltada = signal<string | null>(null);
  private temporizador?: ReturnType<typeof setTimeout>;
  /** Attack already shown when it was ordered, so its result does not flash a second time. */
  private ataqueAdelantado: Ataque | null = null;

  protected readonly repeticion = signal<Repeticion | null>(null);
  protected readonly paso = signal(0);
  protected readonly reproduciendo = signal(false);
  private reloj?: ReturnType<typeof setInterval>;

  /** The live state or, while replaying, the board of the current frame. */
  protected readonly estado = computed(() => {
    const e = this.batalla()?.estado ?? null;
    const r = this.repeticion();
    if (!e || !r) {
      return e;
    }
    const f = r.fotogramas[this.paso()];
    const porId = new Map(f.unidades.map((u) => [u.id, u]));
    return {
      ...e,
      ronda: f.ronda,
      bando_activo: f.bando_activo,
      puntos: f.puntos,
      unidades: e.unidades.map((u) => ({ ...u, ...porId.get(u.id), ha_atacado: false })),
    };
  });
  protected readonly radio = RADIO;

  /** The viewer plays the side whose turn it is. */
  protected readonly miTurno = computed(() => {
    const b = this.batalla();
    return (
      !!b &&
      !b.interrumpida &&
      b.estado.estado === 'en_juego' &&
      b.mis_bandos.includes(b.estado.bando_activo)
    );
  });

  protected readonly dimensiones = computed(() => {
    const e = this.estado();
    if (!e) {
      return { ancho: 0, alto: 0 };
    }
    return {
      ancho: Math.sqrt(3) * RADIO * (e.tablero.ancho + 0.5),
      alto: RADIO * (2 + 1.5 * (e.tablero.alto - 1)),
    };
  });

  protected readonly celdas = computed(() => {
    const e = this.estado();
    if (!e) {
      return [];
    }
    const alcanzables = new Set((this.accionesVista()?.mover ?? []).map(clave));
    const objetivos = new Set(e.tablero.objetivos.map(clave));
    const celdas = [];
    for (let fila = 0; fila < e.tablero.alto; fila++) {
      for (let col = 0; col < e.tablero.ancho; col++) {
        const k = `${col},${fila}`;
        const [x, y] = centro(col, fila, RADIO);
        celdas.push({
          clave: k,
          casilla: [col, fila] as Casilla,
          x,
          y,
          puntos: puntosHex(x, y, RADIO - 1),
          terreno: e.tablero.terreno[k] ?? null,
          objetivo: objetivos.has(k),
          alcanzable: alcanzables.has(k),
        });
      }
    }
    return celdas;
  });

  protected readonly unidades = computed(() => {
    const e = this.estado();
    const acciones = this.accionesVista();
    return (e?.unidades ?? [])
      .filter((u) => u.miniaturas_vivas > 0)
      .map((u) => {
        const [x, y] = centro(u.posicion[0], u.posicion[1], RADIO);
        return {
          unidad: u,
          x,
          y,
          etiqueta: u.id.split('-')[1],
          vida: (u.miniaturas_vivas - 1 + u.herida_actual / u.heridas) / u.miniaturas,
          disparable: ordenSobre(acciones, u.id) === 'disparar',
          atacable: ['combatir', 'cargar', 'granada'].includes(ordenSobre(acciones, u.id) ?? ''),
          gastada: e!.bando_activo === u.bando && u.ha_atacado,
        };
      });
  });

  protected readonly trazas = computed(() => {
    const unidades = this.estado()?.unidades ?? [];
    const posicion = (id: string) => unidades.find((u) => u.id === id)?.posicion;
    return this.ataques().flatMap((a, i) => {
      const desde = posicion(a.unidad);
      const hasta = posicion(a.objetivo);
      if (!desde || !hasta) {
        return [];
      }
      const [x1, y1] = centro(desde[0], desde[1], RADIO);
      const [x2, y2] = centro(hasta[0], hasta[1], RADIO);
      return [{ id: i, x1, y1, x2, y2, cuerpo: a.cuerpo_a_cuerpo }];
    });
  });

  /** Camera side: the viewer's own side; spectators and hot seat look from side 1. */
  protected readonly miBando = computed(() => {
    const mis = this.batalla()?.mis_bandos ?? [];
    return mis.length === 1 ? mis[0] : null;
  });

  /** Every unit on the table, by side, to find and pick them by name. */
  protected readonly tropas = computed(() => {
    const e = this.estado();
    const acciones = this.accionesVista();
    return this.fuerzas().map((f) => ({
      bando: f.bando,
      nombre: f.nombre,
      unidades: (e?.unidades ?? [])
        .filter((u) => u.bando === f.bando && u.miniaturas_vivas > 0)
        .map((u) => ({
          unidad: u,
          numero: numeroUnidad(u.id),
          vida: vidaRestante(u),
          gastada: e!.bando_activo === u.bando && u.ha_atacado,
          accion: ETIQUETA_ORDEN[ordenSobre(acciones, u.id)!] ?? '',
          bloqueo: acciones?.sin_disparo?.[u.id] ?? '',
          marcas: marcas(u),
        })),
    }));
  });

  protected readonly seleccionada = computed<UnidadBatalla | null>(
    () => this.estado()?.unidades.find((u) => u.id === this.seleccion()) ?? null,
  );

  protected readonly registro = computed(() => {
    const b = this.batalla();
    const r = this.repeticion();
    if (!b) {
      return [];
    }
    const hasta = r?.fotogramas[this.paso()].secuencia ?? Infinity;
    const eventos = (r?.eventos ?? b.eventos).filter((e) => e.secuencia <= hasta);
    return eventos.reverse().map((e) => ({
      id: e.secuencia,
      texto: textoEvento(e, b.estado),
      tirada: tiradaDe(e, this.nombre),
    }));
  });

  protected readonly fuerzas = computed(() =>
    ([1, 2] as const).map((bando) => {
      const b = this.batalla();
      const e = this.estado();
      const vivas = (e?.unidades ?? []).filter((u) => u.bando === bando && u.miniaturas_vivas > 0);
      const datos = b?.bandos.find((x) => x.bando === bando);
      return {
        bando,
        nombre: datos?.nick ?? datos?.lista_nombre ?? `Bando ${bando}`,
        ia: !!datos && datos.usuario_id === null,
        presente: this.presentes().includes(bando),
        faccion: datos?.faccion ?? '',
        puntos: e?.puntos[bando - 1] ?? 0,
        mando: b?.estado.puntos_mando?.[bando - 1] ?? null,
        unidades: vivas.length,
      };
    }),
  );

  /** Outcome seen from the viewer's side; spectators and hot seat get the neutral wording. */
  protected readonly final = computed(() => {
    const b = this.batalla();
    if (!b || b.estado.estado !== 'finalizada') {
      return null;
    }
    const { ganador, motivo_fin, puntos } = b.estado;
    const propio = b.mis_bandos.length === 1 ? b.mis_bandos[0] : null;
    const titulo =
      ganador === null
        ? 'Empate'
        : propio === null
          ? `Victoria del bando ${ganador}`
          : ganador === propio
            ? 'Victoria'
            : 'Derrota';
    return {
      titulo,
      tono:
        ganador === null
          ? 'empate'
          : propio !== null && ganador !== propio
            ? 'derrota'
            : 'victoria',
      detalle: motivo_fin ? `Batalla decidida ${MOTIVOS[motivo_fin]}.` : '',
      puntos,
    };
  });

  protected readonly verTablero = signal(false);

  /** Two different people, one per side: presence and disconnection rules apply. */
  protected readonly online = computed(() => {
    const ids = this.batalla()?.bandos.map((b) => b.usuario_id) ?? [];
    return ids.length === 2 && ids.every((i) => i !== null) && ids[0] !== ids[1];
  });

  protected readonly rivalAusente = computed(() => {
    const b = this.batalla();
    if (
      !b ||
      b.interrumpida ||
      !this.online() ||
      b.mis_bandos.length !== 1 ||
      b.estado.estado !== 'en_juego'
    ) {
      return false;
    }
    const rival = 3 - b.mis_bandos[0];
    return b.estado.bando_activo === rival && this.conectado() && !this.presentes().includes(rival);
  });

  ngOnInit(): void {
    this.cargar();
    const cerrar = this.service.sala(Number(this.id()), () => this.auth.token(), {
      // Our own actions come back with their answer: no need to read the battle again
      version: (v) => !this.enviando() && v > (this.batalla()?.version ?? -1) && this.cargar(),
      presencia: (p) => this.presentes.set(p),
      conexion: (abierta) => {
        this.conectado.set(abierta);
        // Anything missed while offline comes with a fresh read
        if (abierta && this.batalla()) {
          this.cargar();
        }
      },
    });
    this.sonido.iniciarMusica();
    const alCambiarPantalla = () => this.pantallaCompleta.set(!!document.fullscreenElement);
    document.addEventListener('fullscreenchange', alCambiarPantalla);
    this.destroyRef.onDestroy(() => {
      cerrar();
      this.sonido.detenerMusica();
      document.removeEventListener('fullscreenchange', alCambiarPantalla);
      clearTimeout(this.temporizadorAnuncio);
      clearTimeout(this.temporizador);
      clearTimeout(this.temporizadorTirada);
      clearInterval(this.reloj);
    });
  }

  private anunciar(ronda: number, bando: number): void {
    const b = this.batalla()!;
    const nombre = this.fuerzas()[bando - 1].nombre;
    const propio = b.mis_bandos.length === 1 && b.mis_bandos[0] === bando;
    this.anuncio.set({
      titulo: propio ? 'Tu turno' : `Turno de ${nombre}`,
      detalle:
        ronda === 1 && bando === 1 ? 'Ronda 1 de 5. Empieza la batalla' : `Ronda ${ronda} de 5`,
      bando,
    });
    this.sonido.reproducir('turno');
    clearTimeout(this.temporizadorAnuncio);
    this.temporizadorAnuncio = setTimeout(() => this.anuncio.set(null), 2600);
  }

  protected alternarPantallaCompleta(): void {
    if (document.fullscreenElement) {
      document.exitFullscreen();
    } else {
      this.anfitrion.nativeElement.requestFullscreen?.();
    }
  }

  protected abrirGuia(): void {
    this.guia()?.nativeElement.showModal();
  }

  protected cerrarGuia(): void {
    this.guia()?.nativeElement.close();
  }

  protected verRepeticion(): void {
    const b = this.batalla();
    if (!b) {
      return;
    }
    this.error.set(null);
    this.service.repeticion(b.id).subscribe({
      next: (r) => {
        this.seleccion.set(null);
        this.acciones.set(null);
        this.repeticion.set(r);
        this.paso.set(0);
        this.reproducir();
      },
      error: (err) => this.error.set(mensajeError(err)),
    });
  }

  protected salirRepeticion(): void {
    this.pausar();
    this.repeticion.set(null);
    this.verTablero.set(false);
  }

  protected reproducir(): void {
    const r = this.repeticion();
    if (!r) {
      return;
    }
    if (this.paso() >= r.fotogramas.length - 1) {
      this.irA(0);
    }
    clearInterval(this.reloj);
    this.reproduciendo.set(true);
    this.reloj = setInterval(() => {
      if (this.paso() >= r.fotogramas.length - 1) {
        this.pausar();
      } else {
        this.irA(this.paso() + 1);
      }
    }, PASO_REPETICION);
  }

  protected pausar(): void {
    clearInterval(this.reloj);
    this.reproduciendo.set(false);
  }

  protected irA(paso: number): void {
    const r = this.repeticion();
    if (!r) {
      return;
    }
    const destino = Math.max(0, Math.min(paso, r.fotogramas.length - 1));
    this.paso.set(destino);
    const secuencia = r.fotogramas[destino].secuencia;
    const evento = r.eventos.find((e) => e.secuencia === secuencia);
    if (evento?.tipo === 'ataque') {
      this.destellar([evento]);
    }
    if (evento) {
      this.mostrarDados([evento], false);
    }
  }

  protected cambiarVista(): void {
    this.vista3d.update((v) => !v);
    try {
      localStorage.setItem(CLAVE_VISTA, String(this.vista3d()));
    } catch {
      // Storage blocked: the choice lasts for this visit
    }
  }

  protected cambiarVolumen(evento: Event): void {
    this.sonido.volumen.set((evento.target as HTMLInputElement).valueAsNumber);
  }

  protected cambiarMusica(evento: Event): void {
    this.sonido.musica.set((evento.target as HTMLInputElement).valueAsNumber);
  }

  protected reclamarVictoria(): void {
    const b = this.batalla();
    if (!b) {
      return;
    }
    this.error.set(null);
    this.service.reclamarVictoria(b.id).subscribe({
      next: (nueva) => this.mostrar(nueva),
      error: (err) => this.error.set(mensajeError(err)),
    });
  }

  protected cargar(): void {
    this.service.obtener(Number(this.id())).subscribe({
      next: (b) => this.mostrar(b),
      error: (err) => this.error.set(mensajeError(err)),
    });
  }

  protected tocarUnidad(u: UnidadBatalla): void {
    if (this.repeticion()) {
      return;
    }
    const elegida = this.seleccion();
    const acciones = this.accionesVista();
    const orden = elegida ? ordenSobre(acciones, u.id) : null;
    const motivo = elegida && !orden ? acciones?.sin_disparo?.[u.id] : undefined;
    if (elegida && orden === 'cargar') {
      this.prepararTirada({
        tipo: 'cargar',
        unidad: elegida,
        objetivo: u.id,
        repetir: this.repetirConPm(),
      });
    } else if (elegida && orden) {
      this.prepararTirada({ tipo: orden, unidad: elegida, objetivo: u.id });
    } else if (motivo) {
      // Tapping an enemy it cannot shoot says why, and keeps the unit chosen
      this.bloqueo.set(`${u.nombre}: ${motivo}`);
      this.sonido.reproducir('error');
    } else {
      this.elegir(u);
    }
  }

  /** Orders that roll dice wait for the player to throw them in the dice cup. */
  private prepararTirada(accion: Extract<Accion, { lanzamiento?: string }>): void {
    if (this.enviando() || this.lanzando()) {
      return;
    }
    this.bloqueo.set(null);
    const u = this.batalla()?.estado.unidades.find((x) => x.id === accion.unidad);
    const objetivo = 'objetivo' in accion ? ` → ${this.nombre(accion.objetivo)}` : '';
    const titulos = {
      disparar: 'Disparo',
      combatir: 'Combate',
      cargar: 'Carga',
      granada: 'Granadas',
      avanzar: 'Avance',
    };
    this.etapas.set(null);
    this.lanzando.set({
      accion,
      titulo: `${titulos[accion.tipo]}: ${u?.nombre ?? accion.unidad}${objetivo}`,
      previstos: u ? dadosPrevistos(accion.tipo, u) : 6,
    });
  }

  protected lanzarDados(lanzamiento: string): void {
    const pendiente = this.lanzando();
    if (pendiente) {
      this.enviar({ ...pendiente.accion, lanzamiento });
    }
  }

  protected cancelarTirada(): void {
    this.lanzando.set(null);
    this.etapas.set(null);
  }

  /** The dice have landed: the cup goes and the strip keeps the summary. */
  protected tiradaTerminada(): void {
    this.lanzando.set(null);
    this.etapas.set(null);
    this.mostrarDados(this.eventosTirada, false);
    this.eventosTirada = [];
  }

  protected tocarCasilla(casilla: Casilla, alcanzable: boolean): void {
    const elegida = this.seleccion();
    if (elegida && alcanzable) {
      this.enviar({ tipo: 'mover', unidad: elegida, destino: casilla });
    }
  }

  protected cambiarModo(modo: Modo): void {
    this.modo.update((actual) => (actual === modo ? 'normal' : modo));
  }

  protected avanzar(): void {
    const elegida = this.seleccion();
    if (elegida) {
      this.prepararTirada({ tipo: 'avanzar', unidad: elegida, repetir: this.repetirConPm() });
    }
  }

  protected usarEstratagema(nombre: Estratagema): void {
    const elegida = this.seleccion();
    if (elegida) {
      this.enviar({ tipo: 'estratagema', unidad: elegida, nombre });
    }
  }

  /** Show a roll for a while; it fades and goes by itself. */
  protected verDados(tirada: Tirada | null): void {
    if (tirada) {
      clearTimeout(this.temporizadorTirada);
      // A fresh object restarts the strip even when the same roll is shown again
      this.tirada.set({ ...tirada });
      this.temporizadorTirada = setTimeout(() => this.tirada.set(null), duracionTirada(tirada));
    }
  }

  protected terminarTurno(): void {
    this.enviar({ tipo: 'terminar_turno' });
  }

  protected rendirse(): void {
    if (confirm('¿Rendirte? El rival gana la batalla.')) {
      this.enviar({ tipo: 'rendirse' });
    }
  }

  protected teclaUnidad(evento: KeyboardEvent, u: UnidadBatalla): void {
    if (evento.key === 'Enter' || evento.key === ' ') {
      evento.preventDefault();
      this.tocarUnidad(u);
    }
  }

  protected teclaCasilla(evento: KeyboardEvent, casilla: Casilla, alcanzable: boolean): void {
    if (evento.key === 'Enter' || evento.key === ' ') {
      evento.preventDefault();
      this.tocarCasilla(casilla, alcanzable);
    }
  }

  private destellar(ataques: Ataque[]): void {
    clearTimeout(this.temporizador);
    this.ataques.set(ataques);
    this.sonido.reproducir(ataques.some((a) => a.cuerpo_a_cuerpo) ? 'golpe' : 'disparo');
    this.temporizador = setTimeout(() => this.ataques.set([]), 700);
  }

  private readonly nombre = (id: string) =>
    this.batalla()?.estado.unidades.find((u) => u.id === id)?.nombre ?? id;

  /** Put the dice of new events in the tray (all of one action together) for a few seconds. */
  private mostrarDados(eventos: Evento[], sonar = true): void {
    const tiradas = eventos.flatMap((e) => tiradaDe(e, this.nombre) ?? []);
    if (!tiradas.length) {
      return;
    }
    const tirada =
      tiradas.length === 1
        ? tiradas[0]
        : {
            titulo: tiradas[0].titulo,
            grupos: tiradas.flatMap((t, i) =>
              t.grupos.map((g) => ({ ...g, titulo: i ? `${t.titulo} · ${g.titulo}` : g.titulo })),
            ),
          };
    this.verDados(tirada);
    if (sonar) {
      this.sonido.reproducir('dados');
    }
  }

  private elegir(u: UnidadBatalla): void {
    this.bloqueo.set(null);
    if (u.id !== this.seleccion()) {
      this.modo.set('normal');
    }
    this.seleccion.set(u.id);
    // The server sends what every unit of the side in play can do: picking one is instant
    const b = this.batalla();
    const propia = !!b && this.miTurno() && u.bando === b.estado.bando_activo;
    this.acciones.set(propia ? (b.acciones[u.id] ?? null) : null);
    if (propia) {
      this.sonido.reproducir('seleccion');
    }
  }

  /** Show the order at once; the server's answer then confirms it (or the battle is read again). */
  private adelantar(accion: Accion): void {
    if (accion.tipo === 'mover') {
      this.batalla.update(
        (b) =>
          b && {
            ...b,
            estado: {
              ...b.estado,
              unidades: b.estado.unidades.map((u) =>
                u.id === accion.unidad ? { ...u, posicion: accion.destino, ha_movido: true } : u,
              ),
            },
          },
      );
      this.acciones.set(null);
      this.sonido.reproducir('mover');
    } else if (accion.tipo === 'disparar' || accion.tipo === 'combatir') {
      this.ataqueAdelantado = {
        unidad: accion.unidad,
        objetivo: accion.objetivo,
        cuerpo_a_cuerpo: accion.tipo === 'combatir',
      };
      this.destellar([this.ataqueAdelantado]);
      this.acciones.set(null);
    } else if (accion.tipo !== 'terminar_turno' && accion.tipo !== 'rendirse') {
      this.acciones.set(null);
    }
  }

  private enviar(accion: Accion): void {
    const b = this.batalla();
    if (!b || this.enviando()) {
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    this.adelantar(accion);
    this.service.actuar(b.id, b.version, accion).subscribe({
      next: (nueva) => {
        this.enviando.set(false);
        this.mostrar(nueva);
      },
      error: (err: HttpErrorResponse) => {
        this.enviando.set(false);
        this.ataqueAdelantado = null;
        this.cancelarTirada();
        this.error.set(mensajeError(err));
        this.sonido.reproducir('error');
        // Undo what was shown in advance: the server's state is the truth
        this.cargar();
      },
    });
  }

  private mostrar(b: BatallaModelo): void {
    const vista = this.batalla()?.estado.secuencia ?? b.estado.secuencia;
    const adelantado = this.ataqueAdelantado;
    this.ataqueAdelantado = null;
    const nuevos = b.eventos.flatMap((e) =>
      e.tipo === 'ataque' &&
      e.secuencia > vista &&
      !(adelantado && e.unidad === adelantado.unidad && e.objetivo === adelantado.objetivo)
        ? [e]
        : [],
    );
    if (nuevos.length) {
      this.destellar(nuevos);
    }
    const recientes = b.eventos.filter((e) => e.secuencia > vista);
    const conDados = recientes.filter((e) => e.tipo !== 'fin_turno');
    if (this.lanzando() && !this.etapas()) {
      // The player's own throw: the dice in the cup land on these results, then the strip
      this.eventosTirada = conDados;
      this.etapas.set(etapasDe(conDados.flatMap((e) => tiradaDe(e, this.nombre) ?? [])));
    } else if (this.batalla()) {
      // The opening read shows no old dice; later ones show what was just rolled
      this.mostrarDados(conDados);
    }
    if (recientes.some((e) => e.tipo === 'carga' && e.exito)) {
      this.sonido.reproducir('carga');
    }
    if (recientes.some((e) => e.tipo === 'estratagema')) {
      this.sonido.reproducir('estratagema');
    }
    if (recientes.some((e) => (e.tipo === 'ataque' || e.tipo === 'granada') && e.destruida)) {
      setTimeout(() => this.sonido.reproducir('destruida'), 250);
    }
    const acaba = this.batalla()?.estado.estado === 'en_juego' && b.estado.estado === 'finalizada';
    const mismoTurno = this.batalla()?.estado.bando_activo === b.estado.bando_activo;
    this.batalla.set(b);
    if (acaba) {
      this.sonido.reproducir(this.final()?.tono === 'derrota' ? 'derrota' : 'victoria');
    }
    const elegida =
      mismoTurno &&
      b.estado.unidades.find((u) => u.id === this.seleccion() && u.miniaturas_vivas > 0);
    if (elegida) {
      this.elegir(elegida);
    } else {
      this.seleccion.set(null);
      this.acciones.set(null);
    }
  }
}

function leerVista(): boolean {
  try {
    return localStorage.getItem(CLAVE_VISTA) !== 'false';
  } catch {
    return true;
  }
}

/** Dice to throw before the server says how many: about one per attack, a pair for a charge. */
function dadosPrevistos(tipo: string, u: UnidadBatalla): number {
  if (tipo === 'cargar') {
    return 2;
  }
  if (tipo === 'avanzar') {
    return 1;
  }
  if (tipo === 'granada') {
    return 6;
  }
  const armas = u.armas.filter((a) => a.tipo === (tipo === 'combatir' ? 'cuerpo' : 'distancia'));
  const ataques = armas.reduce((total, a) => total + (Number.parseInt(a.ataques, 10) || 3), 0);
  return Math.max(1, Math.min(30, ataques * u.miniaturas_vivas));
}

/** Rules 2 states worth a tag in the forces list. */
function marcas(u: UnidadBatalla): string[] {
  return [
    u.acobardada ? 'Desmoralizada' : '',
    u.en_guardia ? 'En guardia' : '',
    u.cuerpo_a_tierra ? 'Cuerpo a tierra' : '',
  ].filter(Boolean);
}

function clave(c: Casilla): string {
  return `${c[0]},${c[1]}`;
}
