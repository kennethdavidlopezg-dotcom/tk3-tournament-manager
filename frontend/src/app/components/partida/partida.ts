import { Component, DestroyRef, OnInit, computed, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CartaVista, Lado, LadoVista, PartidaVista } from '../../models/partida';
import { PartidaService } from '../../services/partida.service';
import { mensajeError } from '../../services/mensaje-error';
import { Carta } from '../carta/carta';
import { ParticipanteLogo } from '../participante-logo/participante-logo';
import { ladoEnTurno } from './turno';

const SONDEO_MS = 2000;

const MOTIVOS: Record<NonNullable<PartidaVista['motivo_fin']>, string> = {
  manos: 'por manos ganadas',
  desempate: 'por desempate de ki',
  abandono: 'por abandono del rival',
};

@Component({
  selector: 'app-partida',
  imports: [RouterLink, Carta, ParticipanteLogo],
  templateUrl: './partida.html',
  styleUrl: './partida.scss',
})
export class Partida implements OnInit {
  private readonly service = inject(PartidaService);

  /** Route param, bound by withComponentInputBinding(). */
  readonly id = input.required<string>();

  protected readonly vista = signal<PartidaVista | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly enviando = signal(false);
  protected readonly seleccion = signal<number | null>(null);
  protected readonly transformar = signal(false);
  protected readonly confirmarAbandono = signal(false);
  /** Hot-seat: the side whose deck is uncovered on this device right now. */
  private readonly ladoDescubierto = signal<Lado | null>(null);

  protected readonly enTurno = computed(() => {
    const v = this.vista();
    return v ? ladoEnTurno(v) : null;
  });

  protected readonly hotSeat = computed(() => this.vista()?.mis_lados.length === 2);

  /** Covers the deck between turns so the other player does not see it. */
  protected readonly tapado = computed(
    () => this.hotSeat() && this.enTurno() !== null && this.enTurno() !== this.ladoDescubierto(),
  );

  protected readonly ladoActivo = computed<LadoVista | null>(() => {
    const lado = this.enTurno();
    return lado ? (this.vista()?.lados[lado - 1] ?? null) : null;
  });

  /** Online: the other player, who we may be waiting for. */
  protected readonly rival = computed(() => {
    const v = this.vista();
    return v?.mis_lados.length === 1 ? v.lados[2 - v.mis_lados[0]] : null;
  });

  protected readonly cartasRival = computed(() =>
    Array.from({ length: this.rival()?.cartas_restantes ?? 0 }),
  );

  protected readonly cartaElegida = computed<CartaVista | null>(
    () => this.ladoActivo()?.mazo?.find((c) => c.id === this.seleccion()) ?? null,
  );

  protected readonly puedeTransformar = computed(
    () => !!this.cartaElegida()?.transformacion_nombre && !this.ladoActivo()?.transformacion_usada,
  );

  protected readonly ultimaMano = computed(() => this.vista()?.manos.at(-1) ?? null);

  protected readonly ganador = computed(() => {
    const v = this.vista();
    return v?.ganador_lado ? v.lados[v.ganador_lado - 1] : null;
  });

  protected readonly motivo = computed(() => {
    const motivo = this.vista()?.motivo_fin;
    return motivo ? MOTIVOS[motivo] : '';
  });

  constructor() {
    // Online: refresh while waiting for the rival (or watching); stops once the game is over
    const temporizador = setInterval(() => {
      const v = this.vista();
      if (v?.estado === 'en_juego' && this.enTurno() === null && !this.enviando()) {
        this.cargar();
      }
    }, SONDEO_MS);
    inject(DestroyRef).onDestroy(() => clearInterval(temporizador));
  }

  ngOnInit(): void {
    this.cargar();
  }

  protected cargar(): void {
    this.service.obtener(Number(this.id())).subscribe({
      next: (v) => {
        this.vista.set(v);
        this.error.set(null);
      },
      error: (err) => this.error.set(mensajeError(err)),
    });
  }

  protected descubrir(): void {
    this.ladoDescubierto.set(this.enTurno());
  }

  protected elegir(carta: CartaVista): void {
    this.seleccion.set(carta.id);
    if (!carta.transformacion_nombre) {
      this.transformar.set(false);
    }
  }

  protected jugar(): void {
    const lado = this.enTurno();
    const cartaId = this.seleccion();
    if (!lado || cartaId === null) {
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    this.service
      .jugar(Number(this.id()), {
        lado,
        carta_id: cartaId,
        transformar: this.transformar() && this.puedeTransformar(),
      })
      .subscribe({
        next: (v) => {
          this.vista.set(v);
          this.seleccion.set(null);
          this.transformar.set(false);
          this.enviando.set(false);
        },
        error: (err) => {
          this.error.set(mensajeError(err));
          this.enviando.set(false);
          this.cargar();
        },
      });
  }

  protected abandonar(): void {
    const v = this.vista();
    const lado = this.enTurno() ?? v?.mis_lados[0];
    if (!v || !lado) {
      return;
    }
    this.enviando.set(true);
    this.service.abandonar(v.id, lado).subscribe({
      next: (nueva) => {
        this.vista.set(nueva);
        this.confirmarAbandono.set(false);
        this.enviando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.enviando.set(false);
      },
    });
  }
}
