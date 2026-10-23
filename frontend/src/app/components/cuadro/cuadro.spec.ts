import { TestBed } from '@angular/core/testing';
import { Combate, TorneoDetalle } from '../../models/torneo';
import { Cuadro } from './cuadro';

const combate = (c: Partial<Combate>): Combate => ({
  id: 0,
  ronda: 1,
  posicion: 1,
  participante1_id: null,
  participante2_id: null,
  ganador_id: null,
  estado: 'pendiente',
  es_bye: false,
  ...c,
});

// 3 participants: one BYE (1 goes through) and one pending fight (2 vs 3)
const torneo: TorneoDetalle = {
  id: 1,
  nombre: 'Copa',
  estado: 'en_curso',
  ganador_id: null,
  ganador_nick: null,
  num_participantes: 3,
  cuadro_generado: true,
  fecha_creacion: '',
  fecha_actualizacion: '',
  total_rondas: 2,
  ronda_actual: 1,
  participantes: [1, 2, 3].map((id) => ({ id, nick: `P${id}`, logo: null, activo: true })),
  combates: [
    combate({
      id: 1,
      posicion: 1,
      participante1_id: 1,
      ganador_id: 1,
      estado: 'finalizado',
      es_bye: true,
    }),
    combate({ id: 2, posicion: 2, participante1_id: 2, participante2_id: 3 }),
  ],
};

describe('Cuadro', () => {
  it('shows every round and who already advanced into fights not generated yet', async () => {
    const fixture = TestBed.createComponent(Cuadro);
    fixture.componentRef.setInput('torneo', torneo);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;

    const titulos = [...el.querySelectorAll('.ronda h3')].map((h) => h.textContent?.trim());
    expect(titulos).toEqual(['Semifinales', 'Final']);

    const final = el.querySelector('.ultima .combate') as HTMLElement;
    expect(final.classList).toContain('prevista');
    expect(final.textContent).toContain('P1');
    expect(final.textContent).toContain('Por decidir');
    expect(el.querySelectorAll('.combate.bye').length).toBe(1);
  });
});
