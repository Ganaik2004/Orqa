import { useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import {
  DndContext,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
} from '@dnd-kit/core'
import { SortableContext, useSortable, verticalListSortingStrategy } from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import { useServerStore } from '../../store/store'
import type { Session, Worktree } from '../../api/types'
import { StatusDot } from '../shared/StatusDot'
import { NewProjectDialog } from '../dialogs/NewProjectDialog'
import { reorderWorktree } from '../../api/client'
import { reorderSortOrder } from '../../lib/reorder'
import './LeftSidebar.css'

// One draggable worktree row. The drag surface is the name; the sessions
// inside stay ordinary Links. The parent's 4px activation distance means a
// plain click never starts a drag.
function SortableWorktreeRow({ wt, children }: { wt: Worktree; children: ReactNode }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: wt.id,
  })
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.6 : 1,
  }
  return (
    <div ref={setNodeRef} style={style} className="sidebar__worktree">
      <p className="sidebar__worktree-name" {...attributes} {...listeners}>
        {wt.name ?? wt.branch}
      </p>
      {children}
    </div>
  )
}

// The map of the daemon's world: projects -> worktrees -> sessions. P12 makes
// worktrees draggable within their project — drag a row and the daemon
// remembers the new order via the fractional sortOrder midpoint.
export function LeftSidebar() {
  const projects = useServerStore((s) => s.projects)
  const worktrees = useServerStore((s) => s.worktrees)
  const sessions = useServerStore((s) => s.sessions)
  const loading = useServerStore((s) => s.loading)
  const error = useServerStore((s) => s.error)
  const load = useServerStore((s) => s.load)
  const [newProjectOpen, setNewProjectOpen] = useState(false)

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 4 } }))

  useEffect(() => {
    void load()
  }, [load])

  const visibleProjects = projects.filter((p) => !p.hidden)
  const worktreesByProject = new Map<string, Worktree[]>()
  for (const wt of worktrees) {
    if (wt.hiddenAt) continue
    const list = worktreesByProject.get(wt.projectId) ?? []
    list.push(wt)
    worktreesByProject.set(wt.projectId, list)
  }
  const sessionsByWorktree = new Map<string, Session[]>()
  for (const s of sessions) {
    if (s.archivedAt) continue
    const key = s.worktreeId ?? `project:${s.projectId}`
    const list = sessionsByWorktree.get(key) ?? []
    list.push(s)
    sessionsByWorktree.set(key, list)
  }

  const sessionRow = (s: Session) => (
    <Link key={s.id} className="sidebar__session" to={`/session/${s.id}`}>
      <StatusDot state={s.state} />
      <span className="sidebar__session-name">{s.name ?? s.type}</span>
    </Link>
  )

  const handleWorktreeDragEnd = (projectId: string, event: DragEndEvent) => {
    const { active, over } = event
    if (!over || active.id === over.id) return
    const ordered = (worktreesByProject.get(projectId) ?? [])
      .slice()
      .sort((a, b) => a.sortOrder - b.sortOrder)
    const fromIndex = ordered.findIndex((w) => w.id === active.id)
    const toIndex = ordered.findIndex((w) => w.id === over.id)
    if (fromIndex === -1 || toIndex === -1) return
    const result = reorderSortOrder(
      ordered.map((w) => ({ id: w.id, sortOrder: w.sortOrder })),
      fromIndex,
      toIndex,
    )
    if (result) void reorderWorktree(result.id, result.sortOrder)
  }

  return (
    <div className="sidebar">
      <button type="button" className="sidebar__new" onClick={() => setNewProjectOpen(true)}>
        + New project
      </button>
      {loading && <p className="sidebar__note">Loading…</p>}
      {error && (
        <div className="sidebar__error">
          <p className="sidebar__note">{error}</p>
          <button type="button" className="sidebar__retry" onClick={() => void load()}>
            Retry
          </button>
        </div>
      )}
      {!loading && !error && visibleProjects.length === 0 && (
        <p className="sidebar__note">No projects yet. Create your first project.</p>
      )}
      {visibleProjects.map((project) => {
        const orderedWorktrees = (worktreesByProject.get(project.id) ?? [])
          .slice()
          .sort((a, b) => a.sortOrder - b.sortOrder)
        return (
          <div key={project.id} className="sidebar__project">
            <Link className="sidebar__project-name" to={`/project/${project.id}`}>
              {project.name}
            </Link>
            <DndContext sensors={sensors} onDragEnd={(e) => handleWorktreeDragEnd(project.id, e)}>
              <SortableContext
                items={orderedWorktrees.map((w) => w.id)}
                strategy={verticalListSortingStrategy}
              >
                {orderedWorktrees.map((wt) => (
                  <SortableWorktreeRow key={wt.id} wt={wt}>
                    {(sessionsByWorktree.get(wt.id) ?? []).map(sessionRow)}
                  </SortableWorktreeRow>
                ))}
              </SortableContext>
            </DndContext>
            {(sessionsByWorktree.get(`project:${project.id}`) ?? []).map(sessionRow)}
          </div>
        )
      })}
      {newProjectOpen ? (
        <NewProjectDialog
          open
          onClose={() => setNewProjectOpen(false)}
          onCreated={() => {
            setNewProjectOpen(false)
            void load()
          }}
        />
      ) : null}
    </div>
  )
}
