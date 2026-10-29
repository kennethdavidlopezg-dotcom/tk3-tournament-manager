import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ParticipanteService } from '../../services/participante.service';
import { AvisosService } from '../../services/avisos.service';
import { mensajeError } from '../../services/mensaje-error';
import { ParticipanteLogo } from '../participante-logo/participante-logo';

const TIPOS_LOGO = ['image/png', 'image/jpeg', 'image/webp', 'image/gif'];
const MAX_LOGO_KB = 200;

@Component({
  selector: 'app-participante-form',
  imports: [ReactiveFormsModule, RouterLink, ParticipanteLogo],
  templateUrl: './participante-form.html',
  styleUrl: './participante-form.scss',
})
export class ParticipanteForm implements OnInit {
  private readonly avisos = inject(AvisosService);
  private readonly service = inject(ParticipanteService);
  private readonly router = inject(Router);

  /** Route param, bound by withComponentInputBinding(); absent when creating. */
  readonly id = input<string>();

  protected readonly esEdicion = computed(() => this.id() !== undefined);
  protected readonly cargando = signal(false);
  protected readonly guardando = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly errorLogo = signal<string | null>(null);
  protected readonly logo = signal<string | null>(null);

  protected readonly form = inject(NonNullableFormBuilder).group({
    nick: ['', [Validators.required, Validators.maxLength(100), Validators.pattern(/\S/)]],
    activo: [true],
  });

  ngOnInit(): void {
    const id = this.id();
    if (id === undefined) {
      return;
    }
    this.cargando.set(true);
    this.service.obtener(Number(id)).subscribe({
      next: (p) => {
        this.form.setValue({ nick: p.nick, activo: p.activo });
        this.logo.set(p.logo);
        this.cargando.set(false);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.cargando.set(false);
      },
    });
  }

  protected elegirLogo(event: Event): void {
    const campo = event.target as HTMLInputElement;
    const archivo = campo.files?.[0];
    campo.value = '';
    this.errorLogo.set(null);
    if (!archivo) {
      return;
    }
    if (!TIPOS_LOGO.includes(archivo.type)) {
      this.errorLogo.set('Usa una imagen PNG, JPG, WEBP o GIF.');
      return;
    }
    if (archivo.size > MAX_LOGO_KB * 1024) {
      this.errorLogo.set(`La imagen pesa más de ${MAX_LOGO_KB} KB. Elige una más pequeña.`);
      return;
    }
    // Stored as a Base64 data URL in the `logo` column
    const lector = new FileReader();
    lector.onload = () => this.logo.set(lector.result as string);
    lector.readAsDataURL(archivo);
  }

  protected guardar(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const { nick, activo } = this.form.getRawValue();
    const datos = { nick: nick.trim(), activo, logo: this.logo() };
    const id = this.id();
    const peticion =
      id === undefined ? this.service.crear(datos) : this.service.actualizar(Number(id), datos);

    this.guardando.set(true);
    this.error.set(null);
    peticion.subscribe({
      next: () => {
        this.avisos.hecho(id === undefined ? 'Jugador creado' : 'Jugador guardado');
        this.router.navigate(['/participantes']);
      },
      error: (err) => {
        this.error.set(mensajeError(err));
        this.guardando.set(false);
      },
    });
  }
}
