// PIA prototype: the user sees the proposed web search queries and can send, edit or cancel them.
// The server sends nothing to the search providers until this card is answered (see query_approval.py).
import { useEffect, useState } from "react";
import { MagnifyingGlass, X } from "@phosphor-icons/react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export interface QueryApprovalRequest {
    turnId: string;
    queries: string[];
}

interface QueryApprovalCardProps {
    request: QueryApprovalRequest;
    onAnswer: (turnId: string, queries: string[]) => void;
}

export function QueryApprovalCard({ request, onAnswer }: QueryApprovalCardProps) {
    const [queries, setQueries] = useState<string[]>(request.queries);

    useEffect(() => {
        setQueries(request.queries);
    }, [request.turnId, request.queries]);

    const toSend = queries.map((query) => query.trim()).filter((query) => query.length > 0);
    const edited =
        toSend.length !== request.queries.length ||
        toSend.some((query, index) => query !== request.queries[index]);

    return (
        <div
            data-testid="query-approval"
            className="w-full rounded-xl border border-amber-300 bg-amber-50 p-4 mb-2 text-sm shadow-lg dark:bg-neutral-800 dark:border-amber-700"
        >
            <div className="flex items-center gap-2 font-semibold">
                <MagnifyingGlass className="h-4 w-4" />
                Khoj wants to search the web
            </div>
            <p className="mt-1 text-muted-foreground">
                These searches will be sent to the search providers. Nothing is sent until you
                choose.
            </p>
            <div className="mt-3 flex flex-col gap-2">
                {queries.map((query, index) => (
                    <div key={index} className="flex items-center gap-2">
                        <Input
                            aria-label={`Search ${index + 1}`}
                            value={query}
                            onChange={(event) =>
                                setQueries(
                                    queries.map((q, i) => (i === index ? event.target.value : q)),
                                )
                            }
                            className="bg-background"
                        />
                        <Button
                            variant="ghost"
                            size="icon"
                            aria-label={`Remove search ${index + 1}`}
                            onClick={() => setQueries(queries.filter((_, i) => i !== index))}
                        >
                            <X className="h-4 w-4" />
                        </Button>
                    </div>
                ))}
            </div>
            <div className="mt-3 flex justify-end gap-2">
                <Button variant="outline" onClick={() => onAnswer(request.turnId, [])}>
                    Cancel search
                </Button>
                <Button
                    disabled={toSend.length === 0}
                    onClick={() => onAnswer(request.turnId, toSend)}
                >
                    {edited ? "Send edited" : "Send"}
                </Button>
            </div>
        </div>
    );
}
