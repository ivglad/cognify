import { useEffect } from 'react';
import { useCurrentUser, setLoading } from '@/features/auth';
import { useAppDispatch } from '@/app/store';
import { AppRoutes } from '@/app/routes';
import { TooltipProvider } from '@/components/ui/tooltip';

function App() {
  const dispatch = useAppDispatch();
  const { isLoading, isError } = useCurrentUser();

  useEffect(() => {
    if (!isLoading || isError) {
      dispatch(setLoading(false));
    }
  }, [isLoading, isError, dispatch]);

  return (
    <TooltipProvider>
      <AppRoutes />
    </TooltipProvider>
  );
}

export default App;
