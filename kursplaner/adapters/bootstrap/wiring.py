from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from bw_gui.runtime.app_shell import AppShellConfig

from kursplaner.app_info import APP_INFO, AppInfo
from kursplaner.core.config.path_store import PathValuesStore
from kursplaner.core.config.ui_preferences_store import UiPreferencesStore
from kursplaner.core.flows.lesson_transfer_flow import LessonTransferFlow
from kursplaner.core.flows.lzk_lesson_flow import LzkLessonFlow
from kursplaner.core.flows.plan_lesson_flow import PlanLessonFlow
from kursplaner.core.flows.school_wide_cancellation_flow import SchoolWideCancellationFlow
from kursplaner.core.ports.file_queries import FileQueries
from kursplaner.core.ports.repositories import KompetenzGraphRepository, LessonIndexRepository, PlanRepository
from kursplaner.core.ports.settings_document import SchoolWideCancellationsStore
from kursplaner.core.usecases.action_button_state_usecase import ActionButtonStateUseCase
from kursplaner.core.usecases.apply_school_wide_cancellations_to_new_rows_usecase import (
    ApplySchoolWideCancellationsToNewRowsUseCase,
)
from kursplaner.core.usecases.apply_timetable_change_usecase import ApplyTimetableChangeUseCase
from kursplaner.core.usecases.archive_former_courses_usecase import ArchiveFormerCoursesUseCase
from kursplaner.core.usecases.assign_ablage_rung_usecase import AssignAblageRungUseCase
from kursplaner.core.usecases.bulk_cancellation_coordinator import BulkCancellationCoordinator
from kursplaner.core.usecases.cleanup_lzk_expected_horizon_links_usecase import CleanupLzkExpectedHorizonLinksUseCase
from kursplaner.core.usecases.clear_selected_lesson_usecase import ClearSelectedLessonUseCase
from kursplaner.core.usecases.column_visibility_projection_usecase import ColumnVisibilityProjectionUseCase
from kursplaner.core.usecases.command_executor_usecase import CommandExecutorUseCase
from kursplaner.core.usecases.competence_originals import CompetenceOriginalsBuffer
from kursplaner.core.usecases.convert_to_ausfall_usecase import ConvertToAusfallUseCase
from kursplaner.core.usecases.convert_to_hospitation_usecase import ConvertToHospitationUseCase
from kursplaner.core.usecases.convert_to_lzk_usecase import ConvertToLzkUseCase
from kursplaner.core.usecases.create_plan_usecase import CreatePlanUseCase
from kursplaner.core.usecases.daily_course_log_usecase import DailyCourseLogUseCase
from kursplaner.core.usecases.daily_log_state_usecase import DailyLogStateUseCase
from kursplaner.core.usecases.edit_sequence_ladder_usecase import EditSequenceLadderUseCase
from kursplaner.core.usecases.expected_horizon_topic_query_usecase import ExpectedHorizonTopicQueryUseCase
from kursplaner.core.usecases.export_achievements_report_usecase import ExportAchievementsReportUseCase
from kursplaner.core.usecases.export_expected_horizon_usecase import ExportExpectedHorizonUseCase
from kursplaner.core.usecases.export_learning_path_usecase import ExportLearningPathUseCase
from kursplaner.core.usecases.export_lzk_expected_horizon_usecase import ExportLzkExpectedHorizonUseCase
from kursplaner.core.usecases.export_topic_units_pdf_usecase import ExportTopicUnitsPdfUseCase
from kursplaner.core.usecases.extend_plan_to_next_vacation_usecase import ExtendPlanToNextVacationUseCase
from kursplaner.core.usecases.find_markdown_for_selected_usecase import FindMarkdownForSelectedUseCase
from kursplaner.core.usecases.history_usecase import DEFAULT_MAX_HISTORY, HistoryUseCase
from kursplaner.core.usecases.invalidate_lesson_index_usecase import InvalidateLessonIndexUseCase
from kursplaner.core.usecases.invalidate_repository_caches_usecase import InvalidateRepositoryCachesUseCase
from kursplaner.core.usecases.kompetenzgraph_load_body_usecase import LoadKompetenzNodeBodyUseCase
from kursplaner.core.usecases.kompetenzgraph_load_usecase import LoadKompetenzGraphUseCase
from kursplaner.core.usecases.kompetenzgraph_rebuild_usecase import RebuildKompetenzGraphUseCase
from kursplaner.core.usecases.kompetenzgraph_view_usecase import ComputeKompetenzGraphViewUseCase
from kursplaner.core.usecases.lesson_commands_usecase import LessonCommandsUseCase
from kursplaner.core.usecases.lesson_context_query_usecase import LessonContextQueryUseCase
from kursplaner.core.usecases.lesson_edit_usecase import LessonEditUseCase
from kursplaner.core.usecases.lesson_transfer_usecase import LessonTransferUseCase
from kursplaner.core.usecases.list_lessons_usecase import ListLessonsUseCase
from kursplaner.core.usecases.load_last_ub_insights_usecase import LoadLastUbInsightsUseCase
from kursplaner.core.usecases.load_plan_detail_usecase import LoadPlanDetailUseCase
from kursplaner.core.usecases.load_sequence_ladder_usecase import LoadSequenceLadderUseCase
from kursplaner.core.usecases.mark_unit_as_ub_usecase import MarkUnitAsUbUseCase
from kursplaner.core.usecases.migrate_oberthema_list_usecase import MigrateOberthemaListUseCase
from kursplaner.core.usecases.move_selected_columns_usecase import MoveSelectedColumnsUseCase
from kursplaner.core.usecases.new_lesson_form_usecase import NewLessonFormUseCase
from kursplaner.core.usecases.new_lesson_usecase import NewLessonUseCase
from kursplaner.core.usecases.paste_lesson_usecase import PasteLessonUseCase
from kursplaner.core.usecases.path_settings_usecase import PathSettingsUseCase
from kursplaner.core.usecases.plan_commands_usecase import PlanCommandsUseCase
from kursplaner.core.usecases.plan_overview_query_usecase import PlanOverviewQueryUseCase
from kursplaner.core.usecases.plan_regular_lesson_usecase import PlanRegularLessonUseCase
from kursplaner.core.usecases.query_ub_achievements_usecase import QueryUbAchievementsUseCase
from kursplaner.core.usecases.query_ub_plan_usecase import QueryUbPlanUseCase
from kursplaner.core.usecases.rebuild_file_relation_registry_usecase import RebuildFileRelationRegistryUseCase
from kursplaner.core.usecases.rebuild_lesson_index_usecase import RebuildLessonIndexUseCase
from kursplaner.core.usecases.rebuild_plan_index_usecase import RebuildPlanIndexUseCase
from kursplaner.core.usecases.rebuild_subject_source_index_usecase import RebuildSubjectSourceIndexUseCase
from kursplaner.core.usecases.reconcile_plan_topic_links_usecase import ReconcilePlanTopicLinksUseCase
from kursplaner.core.usecases.reconcile_ub_overview_usecase import ReconcileUbOverviewUseCase
from kursplaner.core.usecases.remove_unit_ub_link_usecase import RemoveUnitUbLinkUseCase
from kursplaner.core.usecases.rename_linked_file_for_row_usecase import RenameLinkedFileForRowUseCase
from kursplaner.core.usecases.repair_lesson_yaml_frontmatter_usecase import RepairLessonYamlFrontmatterUseCase
from kursplaner.core.usecases.restore_selected_from_cancel_usecase import RestoreSelectedFromCancelUseCase
from kursplaner.core.usecases.row_display_mode_usecase import RowDisplayModeUseCase
from kursplaner.core.usecases.save_cell_value_usecase import SaveCellValueUseCase
from kursplaner.core.usecases.school_wide_cancellation_apply_usecase import SchoolWideCancellationApplyUseCase
from kursplaner.core.usecases.school_wide_cancellation_diagnostics_usecase import (
    SchoolWideCancellationDiagnosticsUseCase,
)
from kursplaner.core.usecases.school_wide_cancellation_overlap_query_usecase import (
    SchoolWideCancellationOverlapQueryUseCase,
)
from kursplaner.core.usecases.school_wide_cancellation_preview_usecase import SchoolWideCancellationPreviewUseCase
from kursplaner.core.usecases.school_wide_cancellation_revert_usecase import SchoolWideCancellationRevertUseCase
from kursplaner.core.usecases.sequence_ladder_source import SequenceLadderSource
from kursplaner.core.usecases.subject_sources_usecase import SubjectSourcesUseCase
from kursplaner.core.usecases.sync_lesson_folders_by_date_usecase import SyncLessonFoldersByDateUseCase
from kursplaner.core.usecases.sync_sequence_export_table_usecase import SyncSequenceExportTableUseCase
from kursplaner.core.usecases.sync_topic_sequence_plans_usecase import SyncTopicSequencePlansUseCase
from kursplaner.core.usecases.sync_ub_development_focus_usecase import SyncUbDevelopmentFocusUseCase
from kursplaner.core.usecases.sync_unit_errors_usecase import SyncUnitErrorsUseCase
from kursplaner.core.usecases.timetable_change_usecase import TimetableChangeUseCase
from kursplaner.core.usecases.tracked_write_usecase import TrackedWriteUseCase
from kursplaner.core.usecases.unit_preview_usecase import LoadUnitPreviewUseCase
from kursplaner.core.usecases.unit_warnings_usecase import UnitWarningsUseCase
from kursplaner.core.usecases.update_sequence_goal_field_usecase import UpdateSequenceGoalFieldUseCase
from kursplaner.infrastructure.config import build_settings_stores
from kursplaner.infrastructure.export.achievements_report_pdf_renderer import AchievementsReportPdfRenderer
from kursplaner.infrastructure.export.expected_horizon_markdown_reader import ExpectedHorizonMarkdownReader
from kursplaner.infrastructure.export.expected_horizon_markdown_renderer import ExpectedHorizonMarkdownRenderer
from kursplaner.infrastructure.export.expected_horizon_pdf_renderer import (
    REPORTLAB_AVAILABLE,
    ExpectedHorizonPdfRenderer,
)
from kursplaner.infrastructure.export.export_publisher import ServiceExportPublisher
from kursplaner.infrastructure.export.learning_path_pdf_renderer import LearningPathPdfRenderer
from kursplaner.infrastructure.export.topic_units_markdown_renderer import TopicUnitsMarkdownRenderer
from kursplaner.infrastructure.export.topic_units_pdf_renderer import TopicUnitsPdfRenderer
from kursplaner.infrastructure.rendering.markdown_html_renderer import PythonMarkdownHtmlRenderer
from kursplaner.infrastructure.repositories import FileSystemLessonIndexRepository
from kursplaner.infrastructure.repositories.achievement_requirements_repository import (
    FileSystemAchievementRequirementsRepository,
)
from kursplaner.infrastructure.repositories.file_relation_registry_repository import (
    FileSystemFileRelationRegistryRepository,
)
from kursplaner.infrastructure.repositories.kompetenzgraph_repository import (
    KOMPETENZGRAPH_YAML_AVAILABLE,
    FileSystemKompetenzGraphRepository,
)
from kursplaner.infrastructure.repositories.markdown_repositories import (
    FileSystemCalendarRepository,
    FileSystemCommandRepository,
    FileSystemKompetenzkatalogRepository,
    FileSystemLessonFileRepository,
    FileSystemLessonRepository,
    FileSystemLessonSetupRepository,
    FileSystemPlanRepository,
    FileSystemSubjectSourceRepository,
    FileSystemUbRepository,
)
from kursplaner.infrastructure.repositories.sequence_plan_repository import FileSystemSequencePlanRepository
from kursplaner.infrastructure.storage import configure_file_layer as configure_file_layer  # Re-Export: GUI-Start


class CalendarTermResolver(Protocol):
    """Minimaler Vertrag für Halbjahresauflösung aus Datum."""

    def infer_term_from_date(self, start_date, calendar_dir):
        """Leitet das Halbjahr für ein Datum aus Kalenderdaten ab."""
        ...


@dataclass(frozen=True)
class CliDependencies:
    """Bündelt Abhängigkeiten für den CLI-Adapter."""

    calendar_repo: CalendarTermResolver
    create_plan_usecase: CreatePlanUseCase
    path_values: PathValuesStore


@dataclass(frozen=True)
class GuiDependencies:
    """Bündelt alle GUI-seitig benötigten Use Cases/Flows.

    Diese Struktur ist der einzige Übergabepunkt vom Composition Root in den
    GUI-Adapter und verhindert direkte Infra-Instanziierung in GUI-Modulen.
    """

    max_history: int
    file_queries: FileQueries
    """Dateisystem-Abfragen (Kern-Port) für die wenigen GUI-Stellen, die Domänenfunktionen aufrufen."""
    plan_repo: PlanRepository
    list_lessons_usecase: ListLessonsUseCase
    load_plan_detail_usecase: LoadPlanDetailUseCase
    action_button_state_usecase: ActionButtonStateUseCase
    lesson_transfer: LessonTransferUseCase
    lesson_commands: LessonCommandsUseCase
    plan_overview_query: PlanOverviewQueryUseCase
    lesson_context_query: LessonContextQueryUseCase
    convert_to_lzk: ConvertToLzkUseCase
    lzk_lesson_flow: LzkLessonFlow
    plan_regular_lesson: PlanRegularLessonUseCase
    plan_lesson_flow: PlanLessonFlow
    convert_to_ausfall: ConvertToAusfallUseCase
    convert_to_hospitation: ConvertToHospitationUseCase
    paste_lesson: PasteLessonUseCase
    lesson_transfer_flow: LessonTransferFlow
    command_executor: CommandExecutorUseCase
    history_usecase: HistoryUseCase
    tracked_write_usecase: TrackedWriteUseCase
    subject_sources: SubjectSourcesUseCase
    rebuild_plan_index: RebuildPlanIndexUseCase
    rebuild_subject_source_index: RebuildSubjectSourceIndexUseCase
    rebuild_lesson_index: RebuildLessonIndexUseCase
    invalidate_lesson_index: InvalidateLessonIndexUseCase
    repair_lesson_yaml_frontmatter_usecase: RepairLessonYamlFrontmatterUseCase
    unit_warnings_usecase: UnitWarningsUseCase
    invalidate_repository_caches: InvalidateRepositoryCachesUseCase
    clear_selected_lesson: ClearSelectedLessonUseCase
    move_selected_columns: MoveSelectedColumnsUseCase
    find_markdown_for_selected: FindMarkdownForSelectedUseCase
    restore_selected_from_cancel: RestoreSelectedFromCancelUseCase
    save_cell_value: SaveCellValueUseCase
    rename_linked_file_for_row: RenameLinkedFileForRowUseCase
    path_settings_usecase: PathSettingsUseCase
    ui_preferences: UiPreferencesStore
    """Alle UI-Einstellungen (``ui_preferences.json``); GUI-Module lesen und schreiben nur hierüber."""
    school_wide_cancellations: SchoolWideCancellationsStore
    sequence_plan_repo: FileSystemSequencePlanRepository
    sync_topic_sequence_plans_usecase: SyncTopicSequencePlansUseCase
    update_sequence_goal_field_usecase: UpdateSequenceGoalFieldUseCase
    load_sequence_ladder_usecase: LoadSequenceLadderUseCase
    competence_originals: CompetenceOriginalsBuffer
    edit_sequence_ladder_usecase: EditSequenceLadderUseCase
    assign_ablage_rung_usecase: AssignAblageRungUseCase
    file_relation_registry_repo: FileSystemFileRelationRegistryRepository
    rebuild_file_relation_registry_usecase: RebuildFileRelationRegistryUseCase
    row_display_mode_usecase: RowDisplayModeUseCase
    column_visibility_projection_usecase: ColumnVisibilityProjectionUseCase
    new_lesson_form_usecase: NewLessonFormUseCase
    new_lesson_usecase: NewLessonUseCase
    extend_plan_to_next_vacation_usecase: ExtendPlanToNextVacationUseCase
    timetable_change_usecase: TimetableChangeUseCase
    apply_timetable_change_usecase: ApplyTimetableChangeUseCase
    school_wide_cancellation_flow: SchoolWideCancellationFlow
    school_wide_cancellation_diagnostics_usecase: SchoolWideCancellationDiagnosticsUseCase
    school_wide_cancellation_overlap_query_usecase: SchoolWideCancellationOverlapQueryUseCase
    apply_school_wide_cancellations_to_new_rows_usecase: ApplySchoolWideCancellationsToNewRowsUseCase
    export_topic_units_pdf_usecase: ExportTopicUnitsPdfUseCase | None
    export_topic_units_markdown_usecase: ExportTopicUnitsPdfUseCase
    export_expected_horizon_pdf_usecase: ExportExpectedHorizonUseCase | None
    export_expected_horizon_markdown_usecase: ExportExpectedHorizonUseCase
    export_lzk_expected_horizon_usecase: ExportLzkExpectedHorizonUseCase | None
    export_achievements_report_pdf_usecase: ExportAchievementsReportUseCase | None
    export_learning_path_usecase: ExportLearningPathUseCase | None
    """`None`, wenn `reportlab` fehlt (siehe `REPORTLAB_AVAILABLE`) -- diese fünf
    Usecases erzeugen ausschliesslich PDFs bzw. (LZK) zwingend PDF+Markdown im
    selben Zug und sind ohne `reportlab` nicht sinnvoll nutzbar."""
    cleanup_lzk_expected_horizon_links_usecase: CleanupLzkExpectedHorizonLinksUseCase
    migrate_oberthema_list_usecase: MigrateOberthemaListUseCase
    reconcile_plan_topic_links_usecase: ReconcilePlanTopicLinksUseCase
    sync_unit_errors_usecase: SyncUnitErrorsUseCase
    expected_horizon_topic_query_usecase: ExpectedHorizonTopicQueryUseCase
    lesson_index_repo: LessonIndexRepository
    daily_course_log_usecase: DailyCourseLogUseCase
    daily_log_state_usecase: DailyLogStateUseCase
    mark_unit_as_ub_usecase: MarkUnitAsUbUseCase
    remove_unit_ub_link_usecase: RemoveUnitUbLinkUseCase
    reconcile_ub_overview_usecase: ReconcileUbOverviewUseCase
    query_ub_achievements_usecase: QueryUbAchievementsUseCase
    query_ub_plan_usecase: QueryUbPlanUseCase
    load_last_ub_insights_usecase: LoadLastUbInsightsUseCase
    sync_lesson_folders_by_date_usecase: SyncLessonFoldersByDateUseCase
    archive_former_courses_usecase: ArchiveFormerCoursesUseCase
    load_kompetenz_graph_usecase: LoadKompetenzGraphUseCase | None
    rebuild_kompetenz_graph_usecase: RebuildKompetenzGraphUseCase | None
    load_kompetenz_graph_body_usecase: LoadKompetenzNodeBodyUseCase | None
    """`None`, wenn `PyYAML` fehlt (siehe `KOMPETENZGRAPH_YAML_AVAILABLE`) -- das
    Kompetenzgraph-Popup ist dann in der GUI deaktiviert statt beim Öffnen
    abzustürzen (Mini-ADR `docs/ARCHITEKTUR_KERN.md` §29)."""
    load_unit_preview_usecase: LoadUnitPreviewUseCase
    """Einheitsvorschau (Strg+D); ohne python-markdown liefert sie Rohtext statt HTML."""
    compute_kompetenz_graph_view_usecase: ComputeKompetenzGraphViewUseCase
    """Immer verfügbar (keine I/O, kein PyYAML) -- rein rechnerische
    Sichtbarkeits-Pipeline (Filter/Matchingtiefe/Fokus), von der GUI bei
    jeder Interaktion innerhalb eines bereits geöffneten Popups genutzt."""
    app_info: AppInfo
    shell_config: AppShellConfig


AppDependencies = GuiDependencies


def build_gui_dependencies(program_root: Path, *, max_history: int = DEFAULT_MAX_HISTORY) -> GuiDependencies:
    """Erzeugt die vollständige GUI-Verdrahtung im Composition Root.

    Hier werden konkrete Repository-Implementierungen instanziiert und in
    Use Cases/Flows injiziert. Diese Funktion ist die einzige erlaubte Stelle
    für diese Verdrahtung.

    Args:
        program_root: Programmordner, vom Startskript übergeben (``app.py``); darunter
            ``config/`` (gelesen erst beim ersten Zugriff), zwei Ebenen darüber der
            Arbeitsbereich der relativ gespeicherten Pfade.
        max_history: Tiefe des Undo-Verlaufs.
    """
    settings = build_settings_stores(program_root)
    preferences = settings.ui_preferences
    workspace = settings.path_values.workspace
    file_queries = settings.file_queries
    plan_repo = FileSystemPlanRepository()
    calendar_repo = FileSystemCalendarRepository()
    lesson_repo = FileSystemLessonRepository()
    lesson_index_repo = FileSystemLessonIndexRepository(workspace)
    lesson_file_repo = FileSystemLessonFileRepository()
    lesson_setup_repo = FileSystemLessonSetupRepository()
    subject_source_repo = FileSystemSubjectSourceRepository(settings.path_values)
    ub_repo = FileSystemUbRepository(settings.path_values)
    kompetenzkatalog_repo = FileSystemKompetenzkatalogRepository(settings.path_values)
    kompetenzgraph_repo: KompetenzGraphRepository = FileSystemKompetenzGraphRepository(
        settings.path_values, settings.kompetenzgraph_cache_path
    )

    plan_overview_query = PlanOverviewQueryUseCase(
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        past_cutoff_time_provider=preferences.load_ub_past_cutoff_time,
        next_unit_global_cutoff_enabled_provider=preferences.next_unit_global_cutoff_enabled,
        next_unit_global_cutoff_time_provider=preferences.load_next_unit_cutoff_time,
        file_queries=file_queries,
    )
    list_lessons_usecase = ListLessonsUseCase(
        plan_repo=plan_repo, plan_overview_query=plan_overview_query, file_queries=file_queries
    )
    load_plan_detail_usecase = LoadPlanDetailUseCase(
        plan_repo=plan_repo, lesson_repo=lesson_repo, ub_repo=ub_repo, file_queries=file_queries
    )
    plan_commands = PlanCommandsUseCase(lesson_repo=lesson_repo, file_queries=file_queries)
    lesson_commands = LessonCommandsUseCase(lesson_repo=lesson_repo)
    lesson_edit = LessonEditUseCase(lesson_repo=lesson_repo)
    lesson_transfer = LessonTransferUseCase(
        lesson_repo=lesson_repo,
        lesson_file_repo=lesson_file_repo,
    )
    lesson_context_query = LessonContextQueryUseCase(lesson_repo=lesson_repo)
    # Note: `lesson_index_repo` instantiated for incremental index usage; usecases will be migrated to it.
    subject_sources = SubjectSourcesUseCase(subject_source_repo=subject_source_repo)
    convert_to_lzk = ConvertToLzkUseCase(
        plan_commands=plan_commands,
        lesson_commands=lesson_commands,
        plan_repo=plan_repo,
        lesson_transfer=lesson_transfer,
        file_queries=file_queries,
    )
    lzk_lesson_flow = LzkLessonFlow(convert_to_lzk=convert_to_lzk)
    plan_regular_lesson = PlanRegularLessonUseCase(
        lesson_repo=lesson_repo,
        lesson_commands=lesson_commands,
        plan_repo=plan_repo,
        lesson_transfer=lesson_transfer,
        subject_sources=subject_sources,
        lesson_context_query=lesson_context_query,
        file_queries=file_queries,
    )
    plan_lesson_flow = PlanLessonFlow(plan_regular_lesson=plan_regular_lesson)
    unit_warnings_usecase = UnitWarningsUseCase(lesson_repo=lesson_repo, lesson_edit=lesson_edit)
    convert_to_ausfall = ConvertToAusfallUseCase(
        plan_commands=plan_commands,
        lesson_repo=lesson_repo,
        plan_repo=plan_repo,
        lesson_file_repo=lesson_file_repo,
        ub_repo=ub_repo,
        unit_warnings=unit_warnings_usecase,
        file_queries=file_queries,
    )
    convert_to_hospitation = ConvertToHospitationUseCase(
        plan_repo=plan_repo,
        lesson_repo=lesson_repo,
        lesson_commands=lesson_commands,
        lesson_transfer=lesson_transfer,
        file_queries=file_queries,
    )
    paste_lesson = PasteLessonUseCase(
        lesson_repo=lesson_repo,
        plan_repo=plan_repo,
        plan_commands=plan_commands,
        lesson_transfer=lesson_transfer,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    lesson_transfer_flow = LessonTransferFlow(paste_lesson=paste_lesson)

    command_repo = FileSystemCommandRepository()
    command_executor = CommandExecutorUseCase(command_repo=command_repo, file_queries=file_queries)
    history_usecase = HistoryUseCase(
        command_executor=command_executor,
        max_history=max_history,
        file_queries=file_queries,
    )
    tracked_write_usecase = TrackedWriteUseCase(history_usecase=history_usecase, file_queries=file_queries)
    rebuild_plan_index = RebuildPlanIndexUseCase(plan_repo=plan_repo, file_queries=file_queries)
    rebuild_subject_source_index = RebuildSubjectSourceIndexUseCase(
        subject_source_repo=subject_source_repo, file_queries=file_queries
    )
    rebuild_lesson_index = RebuildLessonIndexUseCase(lesson_index_repo=lesson_index_repo)
    invalidate_lesson_index = InvalidateLessonIndexUseCase(lesson_index_repo=lesson_index_repo)
    repair_lesson_yaml_frontmatter_usecase = RepairLessonYamlFrontmatterUseCase(
        lesson_repo=lesson_repo, file_queries=file_queries
    )
    invalidate_repository_caches = InvalidateRepositoryCachesUseCase(
        plan_repo=plan_repo,
        subject_source_repo=subject_source_repo,
        kompetenzgraph_repo=kompetenzgraph_repo,
        file_queries=file_queries,
    )
    load_kompetenz_graph_usecase = (
        LoadKompetenzGraphUseCase(kompetenzgraph_repo=kompetenzgraph_repo) if KOMPETENZGRAPH_YAML_AVAILABLE else None
    )
    rebuild_kompetenz_graph_usecase = (
        RebuildKompetenzGraphUseCase(kompetenzgraph_repo=kompetenzgraph_repo, load_usecase=load_kompetenz_graph_usecase)
        if load_kompetenz_graph_usecase is not None
        else None
    )
    load_kompetenz_graph_body_usecase = (
        LoadKompetenzNodeBodyUseCase(kompetenzgraph_repo=kompetenzgraph_repo) if KOMPETENZGRAPH_YAML_AVAILABLE else None
    )
    compute_kompetenz_graph_view_usecase = ComputeKompetenzGraphViewUseCase()
    load_unit_preview_usecase = LoadUnitPreviewUseCase(
        lesson_repo=lesson_repo,
        lesson_file_repo=lesson_file_repo,
        markdown_renderer=PythonMarkdownHtmlRenderer(),
    )
    clear_selected_lesson = ClearSelectedLessonUseCase(
        plan_repo=plan_repo,
        plan_commands=plan_commands,
        lesson_repo=lesson_repo,
        lesson_file_repo=lesson_file_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    rename_linked_file_for_row = RenameLinkedFileForRowUseCase(
        plan_repo=plan_repo,
        lesson_transfer=lesson_transfer,
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    move_selected_columns = MoveSelectedColumnsUseCase(
        plan_repo=plan_repo,
        plan_commands=plan_commands,
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    action_button_state_usecase = ActionButtonStateUseCase(
        move_selected_columns=move_selected_columns,
        file_queries=file_queries,
    )
    # expose rename usecase to adapters
    find_markdown_for_selected = FindMarkdownForSelectedUseCase(
        plan_repo=plan_repo,
        lesson_transfer=lesson_transfer,
        file_queries=file_queries,
    )
    restore_selected_from_cancel = RestoreSelectedFromCancelUseCase(
        plan_repo=plan_repo,
        plan_commands=plan_commands,
    )
    row_display_mode_usecase = RowDisplayModeUseCase(file_queries=file_queries)
    column_visibility_projection_usecase = ColumnVisibilityProjectionUseCase()
    sync_ub_development_focus_usecase = SyncUbDevelopmentFocusUseCase(
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    save_cell_value = SaveCellValueUseCase(
        lesson_edit=lesson_edit,
        plan_repo=plan_repo,
        lesson_transfer=lesson_transfer,
        row_display_mode_usecase=row_display_mode_usecase,
        sync_ub_development_focus_usecase=sync_ub_development_focus_usecase,
        file_queries=file_queries,
    )
    path_settings_usecase = PathSettingsUseCase(settings.path_values)
    create_plan_usecase = CreatePlanUseCase(
        plan_repo=plan_repo,
        calendar_repo=calendar_repo,
    )
    new_lesson_form_usecase = NewLessonFormUseCase(
        calendar_repo=calendar_repo,
        kompetenz_repo=kompetenzkatalog_repo,
        workspace=workspace,
    )
    new_lesson_usecase = NewLessonUseCase(
        create_plan_usecase=create_plan_usecase,
        plan_repo=plan_repo,
        lesson_setup_repo=lesson_setup_repo,
    )
    extend_plan_to_next_vacation_usecase = ExtendPlanToNextVacationUseCase(
        plan_repo=plan_repo,
        create_plan_usecase=create_plan_usecase,
    )
    timetable_change_usecase = TimetableChangeUseCase(calendar_repo=calendar_repo)
    apply_timetable_change_usecase = ApplyTimetableChangeUseCase(plan_repo=plan_repo)
    school_wide_cancellation_preview_usecase = SchoolWideCancellationPreviewUseCase(plan_repo=plan_repo)
    school_wide_cancellation_apply_usecase = SchoolWideCancellationApplyUseCase(plan_repo=plan_repo)
    school_wide_cancellation_revert_usecase = SchoolWideCancellationRevertUseCase(plan_repo=plan_repo)
    bulk_cancellation_coordinator = BulkCancellationCoordinator(
        apply_uc=school_wide_cancellation_apply_usecase,
        revert_uc=school_wide_cancellation_revert_usecase,
    )
    school_wide_cancellation_flow = SchoolWideCancellationFlow(
        preview_uc=school_wide_cancellation_preview_usecase,
        coordinator=bulk_cancellation_coordinator,
        store_load=settings.school_wide_cancellations.load,
        store_save=settings.school_wide_cancellations.save,
    )
    school_wide_cancellation_diagnostics_usecase = SchoolWideCancellationDiagnosticsUseCase(plan_repo=plan_repo)
    school_wide_cancellation_overlap_query_usecase = SchoolWideCancellationOverlapQueryUseCase(
        store_load=settings.school_wide_cancellations.load
    )
    apply_school_wide_cancellations_to_new_rows_usecase = ApplySchoolWideCancellationsToNewRowsUseCase(
        plan_repo=plan_repo,
        store_load=settings.school_wide_cancellations.load,
        store_save=settings.school_wide_cancellations.save,
    )
    sequence_plan_repo = FileSystemSequencePlanRepository()
    sync_sequence_export_table_usecase = SyncSequenceExportTableUseCase(sequence_plan_repo=sequence_plan_repo)
    sync_topic_sequence_plans_usecase = SyncTopicSequencePlansUseCase(
        sequence_plan_repo=sequence_plan_repo, sequence_export_sync=sync_sequence_export_table_usecase
    )
    update_sequence_goal_field_usecase = UpdateSequenceGoalFieldUseCase(sequence_plan_repo=sequence_plan_repo)
    sequence_ladder_source = SequenceLadderSource(sequence_plan_repo=sequence_plan_repo, lesson_repo=lesson_repo)
    competence_originals = CompetenceOriginalsBuffer(load_kompetenz_graph_usecase)
    load_sequence_ladder_usecase = LoadSequenceLadderUseCase(
        source=sequence_ladder_source, originals=competence_originals
    )
    edit_sequence_ladder_usecase = EditSequenceLadderUseCase(
        source=sequence_ladder_source,
        sequence_plan_repo=sequence_plan_repo,
        lesson_repo=lesson_repo,
        lesson_edit=lesson_edit,
        tracked_write=tracked_write_usecase,
    )
    assign_ablage_rung_usecase = AssignAblageRungUseCase(
        source=sequence_ladder_source,
        sequence_plan_repo=sequence_plan_repo,
        lesson_repo=lesson_repo,
        lesson_edit=lesson_edit,
        plan_repo=plan_repo,
        plan_commands=plan_commands,
        tracked_write=tracked_write_usecase,
    )
    # `reportlab` ist eine optionale Laufzeitabhaengigkeit (siehe requirements.txt):
    # fehlt sie, bleiben nur die drei PDF-/LZK-Exportwege deaktiviert (GUI zeigt
    # dann einen Hinweis statt abzustuerzen), der Rest der App startet normal.
    export_publisher = ServiceExportPublisher()  # einziger Schreibweg aller Exporte
    export_topic_units_pdf_usecase = (
        ExportTopicUnitsPdfUseCase(
            renderer=TopicUnitsPdfRenderer(),
            sequence_export_sync=sync_sequence_export_table_usecase,
            publisher=export_publisher,
        )
        if REPORTLAB_AVAILABLE
        else None
    )
    export_topic_units_markdown_usecase = ExportTopicUnitsPdfUseCase(
        renderer=TopicUnitsMarkdownRenderer(),
        sequence_export_sync=sync_sequence_export_table_usecase,
        publisher=export_publisher,
    )
    export_learning_path_usecase = (
        ExportLearningPathUseCase(
            renderer=LearningPathPdfRenderer(),
            sequence_export_sync=sync_sequence_export_table_usecase,
            publisher=export_publisher,
        )
        if REPORTLAB_AVAILABLE
        else None
    )
    export_expected_horizon_pdf_usecase = (
        ExportExpectedHorizonUseCase(
            renderer=ExpectedHorizonPdfRenderer(), publisher=export_publisher, file_queries=file_queries
        )
        if REPORTLAB_AVAILABLE
        else None
    )
    expected_horizon_reader = ExpectedHorizonMarkdownReader()
    export_expected_horizon_markdown_usecase = ExportExpectedHorizonUseCase(
        renderer=ExpectedHorizonMarkdownRenderer(),
        publisher=export_publisher,
        existing_reader=expected_horizon_reader,
        file_queries=file_queries,
    )
    expected_horizon_topic_query_usecase = ExpectedHorizonTopicQueryUseCase()
    export_lzk_expected_horizon_usecase = (
        ExportLzkExpectedHorizonUseCase(
            lesson_repo=lesson_repo,
            export_markdown_usecase=export_expected_horizon_markdown_usecase,
            export_pdf_usecase=export_expected_horizon_pdf_usecase,
            topic_query=expected_horizon_topic_query_usecase,
            file_queries=file_queries,
        )
        if export_expected_horizon_pdf_usecase is not None
        else None
    )
    export_achievements_report_pdf_usecase = (
        ExportAchievementsReportUseCase(renderer=AchievementsReportPdfRenderer(), publisher=export_publisher)
        if REPORTLAB_AVAILABLE
        else None
    )
    cleanup_lzk_expected_horizon_links_usecase = CleanupLzkExpectedHorizonLinksUseCase(
        lesson_repo=lesson_repo, file_queries=file_queries
    )
    migrate_oberthema_list_usecase = MigrateOberthemaListUseCase(lesson_repo=lesson_repo, file_queries=file_queries)
    reconcile_plan_topic_links_usecase = ReconcilePlanTopicLinksUseCase(plan_repo=plan_repo)
    sync_unit_errors_usecase = SyncUnitErrorsUseCase(lesson_repo=lesson_repo, file_queries=file_queries)
    daily_course_log_usecase = DailyCourseLogUseCase(
        plan_repo=plan_repo,
        lesson_repo=lesson_repo,
        archive=settings.daily_log_archive,
        workspace=workspace,
        file_queries=file_queries,
    )
    daily_log_state_usecase = DailyLogStateUseCase(settings.app_state)
    mark_unit_as_ub_usecase = MarkUnitAsUbUseCase(
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    remove_unit_ub_link_usecase = RemoveUnitUbLinkUseCase(
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    reconcile_ub_overview_usecase = ReconcileUbOverviewUseCase(
        lesson_repo=lesson_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )
    query_ub_achievements_usecase = QueryUbAchievementsUseCase(
        ub_repo=ub_repo,
        achievement_requirements_repo=FileSystemAchievementRequirementsRepository(),
        plan_repo=plan_repo,
        past_cutoff_time_provider=preferences.load_ub_past_cutoff_time,
        file_queries=file_queries,
    )
    query_ub_plan_usecase = QueryUbPlanUseCase(
        ub_repo=ub_repo,
        plan_repo=plan_repo,
        past_cutoff_time_provider=preferences.load_ub_past_cutoff_time,
        file_queries=file_queries,
    )
    load_last_ub_insights_usecase = LoadLastUbInsightsUseCase(
        ub_repo=ub_repo,
        past_cutoff_time_provider=preferences.load_ub_past_cutoff_time,
    )
    sync_lesson_folders_by_date_usecase = SyncLessonFoldersByDateUseCase(
        lesson_repo=lesson_repo, lesson_file_repo=lesson_file_repo, file_queries=file_queries
    )
    archive_former_courses_usecase = ArchiveFormerCoursesUseCase(
        plan_repo=plan_repo,
        lesson_file_repo=lesson_file_repo,
        file_queries=file_queries,
    )
    file_relation_registry_repo = FileSystemFileRelationRegistryRepository(settings.file_relation_registry_path)
    rebuild_file_relation_registry_usecase = RebuildFileRelationRegistryUseCase(
        plan_repo=plan_repo,
        lesson_repo=lesson_repo,
        relation_registry_repo=file_relation_registry_repo,
        ub_repo=ub_repo,
        file_queries=file_queries,
    )

    return GuiDependencies(
        max_history=max_history,
        file_queries=file_queries,
        plan_repo=plan_repo,
        list_lessons_usecase=list_lessons_usecase,
        load_plan_detail_usecase=load_plan_detail_usecase,
        action_button_state_usecase=action_button_state_usecase,
        lesson_transfer=lesson_transfer,
        plan_overview_query=plan_overview_query,
        lesson_commands=lesson_commands,
        lesson_context_query=lesson_context_query,
        convert_to_lzk=convert_to_lzk,
        lzk_lesson_flow=lzk_lesson_flow,
        plan_regular_lesson=plan_regular_lesson,
        plan_lesson_flow=plan_lesson_flow,
        convert_to_ausfall=convert_to_ausfall,
        convert_to_hospitation=convert_to_hospitation,
        paste_lesson=paste_lesson,
        lesson_transfer_flow=lesson_transfer_flow,
        command_executor=command_executor,
        history_usecase=history_usecase,
        tracked_write_usecase=tracked_write_usecase,
        subject_sources=subject_sources,
        rebuild_plan_index=rebuild_plan_index,
        rebuild_subject_source_index=rebuild_subject_source_index,
        rebuild_lesson_index=rebuild_lesson_index,
        invalidate_lesson_index=invalidate_lesson_index,
        repair_lesson_yaml_frontmatter_usecase=repair_lesson_yaml_frontmatter_usecase,
        unit_warnings_usecase=unit_warnings_usecase,
        invalidate_repository_caches=invalidate_repository_caches,
        clear_selected_lesson=clear_selected_lesson,
        move_selected_columns=move_selected_columns,
        find_markdown_for_selected=find_markdown_for_selected,
        restore_selected_from_cancel=restore_selected_from_cancel,
        save_cell_value=save_cell_value,
        rename_linked_file_for_row=rename_linked_file_for_row,
        path_settings_usecase=path_settings_usecase,
        ui_preferences=preferences,
        school_wide_cancellations=settings.school_wide_cancellations,
        sequence_plan_repo=sequence_plan_repo,
        sync_topic_sequence_plans_usecase=sync_topic_sequence_plans_usecase,
        update_sequence_goal_field_usecase=update_sequence_goal_field_usecase,
        load_sequence_ladder_usecase=load_sequence_ladder_usecase,
        competence_originals=competence_originals,
        edit_sequence_ladder_usecase=edit_sequence_ladder_usecase,
        assign_ablage_rung_usecase=assign_ablage_rung_usecase,
        file_relation_registry_repo=file_relation_registry_repo,
        rebuild_file_relation_registry_usecase=rebuild_file_relation_registry_usecase,
        row_display_mode_usecase=row_display_mode_usecase,
        column_visibility_projection_usecase=column_visibility_projection_usecase,
        new_lesson_form_usecase=new_lesson_form_usecase,
        new_lesson_usecase=new_lesson_usecase,
        extend_plan_to_next_vacation_usecase=extend_plan_to_next_vacation_usecase,
        timetable_change_usecase=timetable_change_usecase,
        apply_timetable_change_usecase=apply_timetable_change_usecase,
        school_wide_cancellation_flow=school_wide_cancellation_flow,
        school_wide_cancellation_diagnostics_usecase=school_wide_cancellation_diagnostics_usecase,
        school_wide_cancellation_overlap_query_usecase=school_wide_cancellation_overlap_query_usecase,
        apply_school_wide_cancellations_to_new_rows_usecase=apply_school_wide_cancellations_to_new_rows_usecase,
        export_topic_units_pdf_usecase=export_topic_units_pdf_usecase,
        export_topic_units_markdown_usecase=export_topic_units_markdown_usecase,
        export_expected_horizon_pdf_usecase=export_expected_horizon_pdf_usecase,
        export_expected_horizon_markdown_usecase=export_expected_horizon_markdown_usecase,
        export_lzk_expected_horizon_usecase=export_lzk_expected_horizon_usecase,
        export_achievements_report_pdf_usecase=export_achievements_report_pdf_usecase,
        export_learning_path_usecase=export_learning_path_usecase,
        cleanup_lzk_expected_horizon_links_usecase=cleanup_lzk_expected_horizon_links_usecase,
        migrate_oberthema_list_usecase=migrate_oberthema_list_usecase,
        reconcile_plan_topic_links_usecase=reconcile_plan_topic_links_usecase,
        sync_unit_errors_usecase=sync_unit_errors_usecase,
        expected_horizon_topic_query_usecase=expected_horizon_topic_query_usecase,
        lesson_index_repo=lesson_index_repo,
        daily_course_log_usecase=daily_course_log_usecase,
        daily_log_state_usecase=daily_log_state_usecase,
        mark_unit_as_ub_usecase=mark_unit_as_ub_usecase,
        remove_unit_ub_link_usecase=remove_unit_ub_link_usecase,
        reconcile_ub_overview_usecase=reconcile_ub_overview_usecase,
        query_ub_achievements_usecase=query_ub_achievements_usecase,
        query_ub_plan_usecase=query_ub_plan_usecase,
        load_last_ub_insights_usecase=load_last_ub_insights_usecase,
        sync_lesson_folders_by_date_usecase=sync_lesson_folders_by_date_usecase,
        archive_former_courses_usecase=archive_former_courses_usecase,
        load_kompetenz_graph_usecase=load_kompetenz_graph_usecase,
        rebuild_kompetenz_graph_usecase=rebuild_kompetenz_graph_usecase,
        load_kompetenz_graph_body_usecase=load_kompetenz_graph_body_usecase,
        load_unit_preview_usecase=load_unit_preview_usecase,
        compute_kompetenz_graph_view_usecase=compute_kompetenz_graph_view_usecase,
        app_info=APP_INFO,
        shell_config=AppShellConfig(
            title=APP_INFO.window_title,
            geometry="1360x780",
            min_width=620,
            min_height=520,
        ),
    )


def build_cli_dependencies(program_root: Path) -> CliDependencies:
    """Erzeugt die CLI-spezifische Verdrahtung im Composition Root.

    Args:
        program_root: Programmordner, vom Startskript übergeben (``planer_cli.py``).
    """
    plan_repo = FileSystemPlanRepository()
    calendar_repo = FileSystemCalendarRepository()
    return CliDependencies(
        calendar_repo=calendar_repo,
        create_plan_usecase=CreatePlanUseCase(
            plan_repo=plan_repo,
            calendar_repo=calendar_repo,
        ),
        path_values=build_settings_stores(program_root).path_values,
    )
