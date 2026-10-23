import { Routes } from '@angular/router';
import { ParticipanteList } from './components/participante-list/participante-list';
import { ParticipanteForm } from './components/participante-form/participante-form';

export const routes: Routes = [
  { path: '', redirectTo: 'participantes', pathMatch: 'full' },
  { path: 'participantes', component: ParticipanteList, title: 'Participantes · TK3' },
  { path: 'participantes/nuevo', component: ParticipanteForm, title: 'Nuevo participante · TK3' },
  { path: 'participantes/:id/editar', component: ParticipanteForm, title: 'Editar participante · TK3' },
  { path: '**', redirectTo: 'participantes' }
];
