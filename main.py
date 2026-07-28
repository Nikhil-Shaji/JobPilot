print("RUNNING UPDATED MAIN.PY")


import os


from collectors.collector_manager import CollectorManager

from normalization.job_normalizer import normalize_job

from normalization.job_filter import filter_job

from normalization.location_filter import location_filter

from knowledge_loader import KnowledgeLoader

from ranking.scorer import calculate_final_score


from tracker.tracker import (
    add_application,
    application_exists
)


from job_queue.job_queue import (
    get_pending_jobs,
    mark_processed
)


from context.selector import select_context

from context.builder import build_context

from context.application_context import (
    create_application_context
)


from application_generator.application_builder import (
    build_application_data
)


from application_generator.content_generator import (
    generate_content
)


from application_generator.cv_generator import (
    generate_cv
)


from application_generator.cover_letter_generator import (
    generate_cover_letter
)


from application_generator.latex_renderer import (
    compile_latex
)


from application_manager.package_builder import (
    create_application_package
)


from automator.university_submitter import UniversitySubmitter





def process_job(
    filename,
    raw_job,
    knowledge
):


    print(
        "\n===================================="
    )


    print(
        raw_job.get("title")
        or
        raw_job.get("position")
        or
        "Unknown Position"
    )


    print(
        raw_job.get("company")
        or
        "Unknown Company"
    )


    print(
        "===================================="
    )



    # -------------------------------------------------
    # Location Filter
    # -------------------------------------------------

    if not location_filter(raw_job):


        print(
            "Skipped location:",
            raw_job.get("location")
        )


        mark_processed(
            filename
        )


        return





    # -------------------------------------------------
    # Job Filter
    # -------------------------------------------------

    if not filter_job(raw_job):


        print(
            "Skipped irrelevant job:",
            raw_job.get("title")
            or
            raw_job.get("position")
        )


        mark_processed(
            filename
        )


        return





    # -------------------------------------------------
    # Normalize Job
    # -------------------------------------------------

    job = normalize_job(
        raw_job
    )


    print(
        "✓ Normalized"
    )





    # -------------------------------------------------
    # Existing Application Check
    # -------------------------------------------------

    existing = application_exists(
        job
    )


    if existing:


        print(
            "Application already exists"
        )


        print(
            existing
        )


        mark_processed(
            filename
        )


        return





    # -------------------------------------------------
    # Ranking
    # -------------------------------------------------

    result = calculate_final_score(
        knowledge,
        job
    )


    print(
        f"✓ Score {result.final_score}"
    )


    print(
        f"✓ Priority {result.priority}"
    )





    # -------------------------------------------------
    # Quality Gate
    # -------------------------------------------------

    if (

        result.priority != "HIGH"

        or

        result.final_score < 75

    ):


        print(
            "Skipping low priority application"
        )


        mark_processed(
            filename
        )


        return



    print(
        "✓ Application approved"
    )





    # -------------------------------------------------
    # Context Selection
    # -------------------------------------------------

    selection = select_context(
        job
    )


    selected_context = selection[
        "selected_context"
    ]


    context_data = build_context(
        selected_context
    )


    print(
        "✓ Context"
    )



    application_context = create_application_context(
        job,
        result,
        context_data
    )


    content = generate_content(
        application_context
    )





    # -------------------------------------------------
    # Build Application Data
    # -------------------------------------------------

    application_data = build_application_data(
        job,
        result,
        context_data
    )


    application_data.update(
        content
    )





    # -------------------------------------------------
    # Generate CV
    # -------------------------------------------------

    cv_tex = generate_cv(
        application_data
    )


    print(
        "✓ CV"
    )





    # -------------------------------------------------
    # Generate Cover Letter
    # -------------------------------------------------

    cover_tex = generate_cover_letter(
        application_data
    )


    print(
        "✓ Cover Letter"
    )





    # -------------------------------------------------
    # Compile PDFs
    # -------------------------------------------------

    output_folder = os.path.join(

        "output",

        "applications",

        job["company"].replace(
            " ",
            "_"
        )

    )


    os.makedirs(
        output_folder,
        exist_ok=True
    )



    cv_pdf = compile_latex(
        cv_tex,
        output_folder
    )


    cover_pdf = compile_latex(
        cover_tex,
        output_folder
    )


    print(
        "✓ PDFs compiled"
    )





    # -------------------------------------------------
    # Create Application Package
    # -------------------------------------------------

    create_application_package(
        output_folder,
        job,
        result,
        cv_pdf,
        cover_pdf
    )


    print(
        "✓ Package"
    )





    # -------------------------------------------------
    # Automator Execution
    # -------------------------------------------------

    if job.get("source") == "university":

        print(
            "Initiating University Submitter..."
        )


        submitter = UniversitySubmitter()


        success = submitter.apply(
            job
        )


        if not success:

            print(
                "[!] Automation failed. Skipping tracker."
            )


            mark_processed(
                filename
            )


            return


        print(
            "✓ Automation Successful"
        )


    else:

        print(
            f"Skipping automation: specific submitter for '{job.get('source')}' not yet configured."
        )





    # -------------------------------------------------
    # Tracker
    # -------------------------------------------------

    tracker_entry = add_application(
        job,
        result
    )


    print(
        "✓ Tracker"
    )


    print(
        tracker_entry
    )





    # -------------------------------------------------
    # Move Job
    # -------------------------------------------------

    mark_processed(
        filename
    )


    print(
        "✓ Done"
    )


    print(
        "====================================\n"
    )







def main():


    collector_manager = CollectorManager()


    collector_manager.run_all()



    loader = KnowledgeLoader()


    knowledge = loader.load_all()



    pending_jobs = get_pending_jobs()



    if not pending_jobs:


        print(
            "No pending jobs found"
        )


        return





    for item in pending_jobs:


        filename = item["file"]

        raw_job = item["data"]



        process_job(
            filename,
            raw_job,
            knowledge
        )








if __name__ == "__main__":

    main()